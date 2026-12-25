cask "model-bar" do
  version "1.2.96"
  sha256 "96bab4fa24061f56f87f7ec12e2325eab0f667868c69c04bf812bc3bc1734e99"

  url "https://github.com/timurabi3/prompt-optimizer-model-bar/releases/download/v#{version}/PromptOptimizerModelBar-macOS-universal.dmg"
  name "Prompt Optimizer Model Bar"
  desc "Floating macOS toolbar for prompt optimization and model selection"
  homepage "https://github.com/timurabi3/prompt-optimizer-model-bar"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: ">= :ventura"

  app "Codex Model Bar.app"

  postflight do
    system_command "/usr/bin/xattr",
                   args:         ["-cr", "#{appdir}/Codex Model Bar.app"],
                   must_succeed: false
  end

  zap trash: [
    "~/Library/Application Support/CodexModelBar",
    "~/Library/Preferences/com.timurabi3.codexmodelbar.plist",
  ]
end
