cask "model-bar" do
  version "1.2.98"
  sha256 "bf2c36a2c4728d7427428c1e8a0f1e0a144b603e7362b985968880b948895552"

  url "https://github.com/timurabi3/prompt-optimizer-model-bar/releases/download/v#{version}/PromptOptimizerModelBar-macOS-universal.dmg"
  name "Prompt Optimizer Model Bar"
  desc "Floating macOS toolbar for prompt optimization and model selection"
  homepage "https://github.com/timurabi3/prompt-optimizer-model-bar"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: :ventura

  app "Codex Model Bar.app"

  zap trash: [
    "~/Library/Application Support/CodexModelBar",
    "~/Library/Preferences/com.timurabi3.codexmodelbar.plist",
  ]

  caveats <<~EOS
    Model Bar is ad-hoc signed (not Apple notarized). If macOS blocks the first launch, run:
      xattr -cr "/Applications/Codex Model Bar.app"
  EOS
end
