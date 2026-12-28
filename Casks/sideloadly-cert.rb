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

  caveats do
    requires_rosetta
    puts <<~EOS
      This cask installs the Intel app from the ZIP release.
      Certificate signing requires a separate zsign installation.
      The app has an ad hoc signature and has not been notarized by Apple.
    EOS
  end
end
