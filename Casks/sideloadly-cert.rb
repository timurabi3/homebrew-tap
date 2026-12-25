cask "sideloadly-cert" do
  version "1.1.2"
  sha256 "936f31b1b1fa64a8f32a5544260726fe4861fff29d366fde5952e2ab2847fd39"

  url "https://github.com/timurabi3/Sideloady-with-cert-signing/releases/download/v#{version}/Sideloadly-Cert-macOS-v#{version}.zip"
  name "Sideloadly-Cert"
  desc "Sideloadly extension for Apple Developer Certificate IPA signing"
  homepage "https://sideloadlycert.de/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: :monterey

  app "Sideloadly-Cert.app"

  zap trash: "~/Library/Application Support/Sideloadly-Cert"

  caveats <<~EOS
    Sideloadly-Cert is ad-hoc signed (not Apple notarized). If macOS blocks the first launch, run:
      xattr -cr "/Applications/Sideloadly-Cert.app"
  EOS
end
