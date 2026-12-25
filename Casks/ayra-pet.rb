cask "ayra-pet" do
  version "1.2.1"
  sha256 "a66ecc530c3d4f83e00211a7e085dfd0f98001b113e1789b4ccad5ba804af940"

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
