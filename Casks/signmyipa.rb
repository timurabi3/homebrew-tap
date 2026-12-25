cask "signmyipa" do
  version "1.0.0"
  sha256 "1a0c8bb84e254621de6be0113a08d537d093feb2a64ffa34f790d00bab760384"

  url "https://github.com/timurabi3/signmyipa-ios-ipa-signer-macos/releases/download/v#{version}/SignMyIPA-macOS.zip"
  name "SignMyIPA"
  desc "Native macOS iOS IPA signer using your own .p12 certificate and profile"
  homepage "https://github.com/timurabi3/signmyipa-ios-ipa-signer-macos"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: ">= :monterey"

  app "SignMyIPA.app"

  postflight do
    system_command "/usr/bin/xattr",
                   args:         ["-cr", "#{appdir}/SignMyIPA.app"],
                   must_succeed: false
  end

  zap trash: "~/Library/Preferences/com.timurabi3.signmyipa.plist"
end
