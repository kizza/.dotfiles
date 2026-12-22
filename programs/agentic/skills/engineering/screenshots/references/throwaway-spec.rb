# A throwaway feature spec for a pull request's screenshots. Lives outside the repository and is run by path:
#
#   ALLOW_CURATED_SCREENSHOTS=true bin/rspec /path/to/punchcard_screenshots_spec.rb
#
# Run once at the merge base and once on the branch. Replace the setup, the path and the selector; keep the
# clock pin, the highlight and the rectangle, which are what make the two runs comparable.
require "rails_helper"

RSpec.describe "Punchcard screenshots", :js do
  # Fixed, so Before and After render the same dates and relative times
  around { |example| travel_to(Time.zone.local(2026, 3, 9, 10, 0)) { example.run } }

  let(:company) { create(:company, time_zone: "Australia/Brisbane") }
  let(:user) { create(:user, company:) }

  before { sign_in_via_cookies user }

  it "captures the week view" do
    visit "/punchcard"

    highlight "[data-testid='punchcard']"

    # The repository's helper: a fixed viewport at a device pixel ratio of 2, animations stilled
    ScreenshotHelper.take_curated_screenshot(page, "Punchcard, week view", viewport: "laptop")
  end

  # Outlines the element in magenta and dims the rest of the screen, as a fixed overlay rather than styles on
  # the element itself, so it works whatever stacking context or overflow the element sits in. Writes the
  # element's rectangle, in CSS pixels, beside where the image lands, for `scripts/crop`.
  def highlight(selector, label: "after")
    page.execute_script(<<~JS, selector)
      const element = document.querySelector(arguments[0]);
      const rect = element.getBoundingClientRect();
      const overlay = document.createElement("div");
      overlay.id = "screenshot-highlight";
      Object.assign(overlay.style, {
        position: "fixed",
        left: rect.left + "px",
        top: rect.top + "px",
        width: rect.width + "px",
        height: rect.height + "px",
        outline: "3px solid #FF00FF",
        outlineOffset: "4px",
        boxShadow: "0 0 0 100vmax rgba(0, 0, 0, 0.15)",
        pointerEvents: "none",
        zIndex: "2147483647",
      });
      document.body.appendChild(overlay);
      window.screenshotHighlightRect = { x: rect.left, y: rect.top, width: rect.width, height: rect.height };
    JS

    rect = page.evaluate_script("window.screenshotHighlightRect")
    File.write(Rails.root.join("public/screenshots/#{label}.rect.json"), rect.merge("scale" => 2).to_json)
  end
end
