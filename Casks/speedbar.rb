cask "speedbar" do
  version "6.0.0"
  sha256 "0d6e7f3bdc0ce28c4e10a8b0d516323f9ac1746f95eafd644cfea2da7ed99f5f"

  url "https://github.com/timurabi3/speedbar-macos-menubar-speedtest/releases/download/v#{version}/SpeedBar.dmg"
  name "SpeedBar"
  desc "Live internet download and upload speed monitor in the macOS menu bar"
  homepage "https://github.com/timurabi3/speedbar-macos-menubar-speedtest"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: ">= :sonoma"

  app "SpeedBar.app"

  postflight do
    system_command "/usr/bin/xattr",
                   args:         ["-cr", "#{appdir}/SpeedBar.app"],
                   must_succeed: false
  end

  zap trash: [
    "~/Library/Application Support/SpeedBar",
    "~/Library/Preferences/com.timurabi3.speedbar.plist",
  ]
end
