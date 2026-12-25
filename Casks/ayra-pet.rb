cask "ayra-pet" do
  version "1.2.1"
  sha256 "a66ecc530c3d4f83e00211a7e085dfd0f98001b113e1789b4ccad5ba804af940"

  url "https://github.com/timurabi3/ayra-pet/releases/download/v#{version}/AyraPet-v#{version}-macOS.dmg",
      verified: "github.com/timurabi3/ayra-pet/"
  name "Ayra Pet"
  desc "AI desktop pet for macOS backed by a local assistant"
  homepage "https://ayrapet.xyz/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: ">= :big_sur"

  app "Ayra Pet.app"

  postflight do
    system_command "/usr/bin/xattr",
                   args:         ["-cr", "#{appdir}/Ayra Pet.app"],
                   must_succeed: false
  end

  zap trash: [
    "~/Library/Application Support/Ayra Pet",
    "~/Library/Preferences/com.timurabi3.ayrapet.plist",
  ]
end
