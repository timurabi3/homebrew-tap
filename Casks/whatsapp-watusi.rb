cask "whatsapp-watusi" do
  version "1.0.0"
  sha256 "da909314b098f38253c4a37b7b663ab3b59a44f343cafd0e51fadfef67cdd21b"

  url "https://github.com/timurabi3/watusi-macos/releases/download/v#{version}/WhatsApp-Watusi-3-macOS-arm64.dmg"
  name "WhatsApp Watusi 3"
  desc "Standalone macOS WhatsApp Catalyst app with Watusi 3 privacy features"
  homepage "https://github.com/timurabi3/watusi-macos"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: ">= :sonoma"

  app "WhatsApp Watusi.app"

  postflight do
    system_command "/usr/bin/xattr",
                   args:         ["-cr", "#{appdir}/WhatsApp Watusi.app"],
                   must_succeed: false
  end

  zap trash: "~/Library/Application Support/WhatsAppWatusi"
end
