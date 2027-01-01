# frozen_string_literal: true

# Capture the SQL a code path sends, one file for each statement, for snapshot.py to measure.
#
#     bin/rails runner <skill>/scripts/capture.rb call.rb <pass>/sql/before <database>
#     bin/rails runner <skill>/scripts/capture.rb call.rb <pass>/sql/before <database> --write
#
# Run it with the application's own runner, in a worktree at the commit to capture. The same call.rb serves both
# commits: a few lines of Ruby that set the tenant and call the code path, such as
#
#     Current.account = Account.find(1)
#     OrdersReport.new(Current.account).rows
#
# Its last value is loaded when it is a relation. <database> is the one you mean to connect to; any other is refused.
# The call runs in one transaction, read-only without --write, with a statement_timeout of 60 seconds, and rolled back.
# That does not undo a job enqueued, a mail sent or a request to another service, and only ActiveRecord::Base's
# connection is in it.
#
# Statements alike but for their values are one file, with the values of the first. Its name is the model, the operation
# and a number in the order sent: order-load-1.sql. At the head of each file:
#
#     -- sent: 12                          how many times. Answers from the query cache are not counted
#     -- binds: [["account_id", "1"]]      the values Rails sent apart from the SQL, which are written into it here
#
# It prints the statements sent and their total. Run it for one record and for several: a total that grows is an n+1.
#
# `ruby capture.rb --help` prints this without starting the application.

if ARGV.include?("--help") || ARGV.length < 3
  puts File.read(__FILE__)[/^# Capture.*?(?=\n\n)/m].gsub(/^# ?/, "")
  exit
end

require "fileutils"
require "json"

class Capture
  QUOTED = /'(?:[^']|'')*'/
  NOT_MEASURED = /\A\s*(?:BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE|SET|SHOW|EXPLAIN)\b/i

  def initialize(call, directory, database, write:)
    @call = call
    @directory = directory
    @database = database
    @write = write
    @sent = {}
  end

  def run
    abort "capture: never in production" if Rails.env.production?
    connected = connection.current_database
    abort "capture: connected to #{connected}, not #{@database}" if connected != @database
    abort "capture: #{@directory} already has files" if Dir.exist?(@directory) && !Dir.empty?(@directory)

    record { call_and_roll_back }
    write_files
  end

  private

  def connection
    ActiveRecord::Base.connection
  end

  def record(&block)
    subscriber = lambda do |*, payload|
      next if payload[:cached] || payload[:name] == "SCHEMA" || payload[:sql].match?(NOT_MEASURED)

      (@sent[without_values(payload[:sql])] ||= []) << payload.slice(:name, :sql, :binds)
    end
    ActiveSupport::Notifications.subscribed(subscriber, "sql.active_record", &block)
  end

  def without_values(sql)
    sql.gsub(%r{/\*.*?\*/}m, "").gsub(QUOTED, "?").gsub(/\$?\b\d+(?:\.\d+)?\b/, "?").gsub(/\?(?:\s*,\s*\?)+/, "?").strip
  end

  def call_and_roll_back
    ActiveRecord::Base.transaction do
      connection.execute("SET TRANSACTION READ ONLY") unless @write
      connection.execute("SET LOCAL statement_timeout = '60s'")
      result = eval(File.read(@call), TOPLEVEL_BINDING.dup, @call)
      result.load if result.is_a?(ActiveRecord::Relation)
      raise ActiveRecord::Rollback
    end
  end

  def write_files
    FileUtils.mkdir_p(@directory)
    numbers = Hash.new(0)
    @sent.each_value do |payloads|
      model = (payloads.first[:name] || "sql").parameterize
      name = "#{model}-#{numbers[model] += 1}"
      File.write(File.join(@directory, "#{name}.sql"), file_for(payloads))
      puts "#{payloads.length.to_s.rjust(6)}  #{name}"
    end
    puts "#{@sent.values.sum(&:length).to_s.rjust(6)}  statements sent"
  end

  def file_for(payloads)
    first = payloads.first
    binds = Array(first[:binds]).map { |bind| [bind.try(:name).to_s, quoted(bind)] }
    <<~HEAD + "#{with_values(first[:sql], binds.map(&:last))}\n"
      -- sent: #{payloads.length}
      -- binds: #{binds.to_json}
    HEAD
  end

  def quoted(bind)
    connection.quote(bind.respond_to?(:value_for_database) ? bind.value_for_database : bind)
  end

  def with_values(sql, values)
    sql.gsub(/#{QUOTED}|\$(\d+)/) { |match| Regexp.last_match(1) ? values.fetch(Regexp.last_match(1).to_i - 1) : match }
  end
end

call, directory, database = ARGV.reject { |argument| argument.start_with?("--") }
Capture.new(call, directory, database, write: ARGV.include?("--write")).run
