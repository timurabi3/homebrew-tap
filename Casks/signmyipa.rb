cask "signmyipa" do
  version "1.0.1"
  sha256 "65bfa1c9ddac4730d10bc7022055201fafd30741d1c93bfe8d29aab3ea54ea85"

  url "https://github.com/timurabi3/signmyipa-ios-ipa-signer-macos/releases/download/v#{version}/SignMyIPA-macOS.zip"
  name "SignMyIPA"
  desc "Native macOS iOS IPA signer using your own .p12 certificate and profile"
  homepage "https://github.com/timurabi3/signmyipa-ios-ipa-signer-macos"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on arch: :arm64
  depends_on macos: :monterey

  app "SignMyIPA.app"

  zap trash: "~/Library/Preferences/com.timurabi3.signmyipa.plist"

  caveats <<~EOS
    The package version identifies the download. The app reports 0.0.0.
    This Apple silicon build retains its original ad hoc signature and has
    no Apple notarization. Leave macOS protections enabled if it won't open.
  EOS
end
