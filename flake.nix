{
  description = "Satucord desktop client (2021 desktop app through wine) + server bits";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" ];
      forAll = f: nixpkgs.lib.genAttrs systems (s: f nixpkgs.legacyPackages.${s});
    in {
      packages = forAll (pkgs: rec {
        # nix run github:satucat/satucord
        # Override the server: satucord.override { host = "your.host"; }
        satucord = pkgs.callPackage ./nix/satucord.nix { };
        default = satucord;
      });

      apps = forAll (pkgs: {
        default = { type = "app"; program = "${self.packages.${pkgs.system}.satucord}/bin/satucord"; };
      });
    };
}
