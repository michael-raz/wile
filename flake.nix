{
  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-26.11";
  };

  outputs =
    { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };

      minotaur = pkgs.python3Packages.callPackage (import ./minotaur.nix) { };
    in
    {
      packages.${system}.default = pkgs.python3Packages.callPackage (import ./default.nix) {
        inherit minotaur;
      };

      overlays.default = final: prev: {
        wile = final.python3Packages.callPackage (import ./default.nix) {
          minotaur = final.python3Packages.callPackage (import ./minotaur.nix) { };
        };
      };

      checks.${system} = builtins.mapAttrs (
        name: pkg: pkg.overrideAttrs { doCheck = true; }
      ) self.packages.${system};
    };
}
