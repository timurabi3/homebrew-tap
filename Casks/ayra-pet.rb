cask "ayra-pet" do
  version "1.3.0"
  sha256 "54c174f512bf035c64634cc3036026510a13d5d145c801d9fdb7df6c8410b83f"

  url "https://github.com/timurabi3/ayra-pet/releases/download/v#{version}/AyraPet-v#{version}-macOS.dmg"
  name "Ayra Pet"
  desc "AI desktop pet for macOS backed by a local assistant"
  homepage "https://ayrapet.xyz/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: :big_sur

  app "Ayra Pet.app"

  zap trash: [
    "~/Library/Application Support/Ayra Pet",
    "~/Library/Preferences/com.timurabi3.ayrapet.plist",
  ]

  caveats <<~EOS
    Ayra Pet is ad-hoc signed (not Apple notarized). If macOS blocks the first launch, run:
      xattr -cr "/Applications/Ayra Pet.app"
  EOS
end
