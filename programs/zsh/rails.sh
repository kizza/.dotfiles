# Restores the newest downloaded backup into the development database. Colima is grown for the restore and put
# back to the profile's own size afterwards: pg_restore wants cores and memory that a working day does not
function redb {
  SECONDS=0
  local colima_config=~/.colima/default/colima.yaml
  local daily_cpu=$(awk '/^cpu:/ {print $2}' "$colima_config")
  local daily_memory=$(awk '/^memory:/ {print $2}' "$colima_config")
  local restored=1

  colima stop && colima start --cpu 6 --memory 8 && script/services start && wait_for_postgres || return 1

  # The audit and projection tables are restored and then emptied: nothing references them, they are the bulkiest
  # tables, and the app refills the projections as schedules are touched
  BACKUP_ID=$(ls tmp/db | tail -n 1 | sed 's/.dump//') JOBS=6 rails db:anon:load &&
    rails runner 'ActiveRecord::Base.connection.execute("TRUNCATE audits, availability_schedules_projected_times")' &&
    restored=0 && notify "Restored" "Database has been restored"

  echo "Returning Colima to ${daily_cpu} cpu and ${daily_memory} GiB"
  colima stop && colima start --cpu "$daily_cpu" --memory "$daily_memory" && script/services start && wait_for_postgres

  minutes=$((SECONDS / 60))
  seconds=$((SECONDS % 60))
  donetick "Completed in ${minutes} minutes and ${seconds} seconds"
  return $restored
}

function wait_for_postgres {
  for _ in {1..60}; do
    pg_isready --host=localhost --quiet && return 0
    sleep 1
  done
  echo "Postgres did not come up within a minute" >&2
  return 1
}

function branch_migrations() {
  since_master | egrep '^db/migrate'
}

function keep_up() {
  "$@"
  # if [[ $? -eq 1 ]]; then
    echo "Server crashed $?, restarting..."
    notify "Server crashed" "Restarting..."
    "$@"  # Re-run the original command
  # fi
}

function freshen_migrations() {
  MIGRATIONS=$(since_master | egrep '^db/(migrate|data)')
  if [ -z "$MIGRATIONS" ]; then
    echo "No migrations to freshen"
    return 0
  fi

  echo $MIGRATIONS | while read -r migration ; do
    # Wait a second, to ensure sequence of freshed migrations
    current_time=$(date +%s); while [[ $(date +%s) -eq $current_time ]]; do :; done
    freshen_migration "$migration"
  done
}

function rollback_branch() {
  MIGRATIONS=$(since_master | egrep '^db/migrate')
  if [ -z "$MIGRATIONS" ]; then
    echo "No migrations to rollback"
    return 0
  fi

  MIGRATIONS_COUNT=$(echo $MIGRATIONS | wc -l)
  REVERT_COUNT=$(($MIGRATIONS_COUNT + 1))
  VERSIONS=$(git ls-tree -r --name-status HEAD db/migrate | tail -$REVERT_COUNT)
  VERSION=$(echo $VERSIONS | head -1 | cut -d'_' -f 1 | cut -d/ -f3)
  # CURRENT_VERSION=$(rails runner 'ActiveRecord::Migrator.current_version')

  heading "Rolling back $MIGRATIONS_COUNT migrations"
  echo $MIGRATIONS
  rails db:migrate VERSION=$VERSION
  git discard db/structure.sql
  exitcode
}

function without_tenant() {
  rails runner 'ActsAsTenant.without_tenant { binding.pry }'
}
