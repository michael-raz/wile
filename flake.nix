{
  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-26.11";
  };

  outputs =
    { self, nixpkgs }:
    let
      pname = "wile";
      version = "0.1.0";
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
    in
    {
      packages.${system}.default = pkgs.stdenv.mkDerivation (final: {
        inherit system pname version;
        src = ./.;

        buildPhase =
          let
            wrapper = pkgs.writeShellScript "wile" ''
              "${pkgs.python314}/bin/python3" ${./main.py} $@
            '';
          in
          ''
            runHook preBuild

            mkdir -p "$out/bin"
            cp ${wrapper} "$out/bin/wile"

            runHook postBuild
          '';

        nativeCheckInputs = with pkgs; [
          ruff
        ];
        checkPhase = ''
          runHook preCheck

          ruff format --check

          runHook postCheck
        '';
      });

      checks.${system} = builtins.mapAttrs (
        name: pkg: pkg.overrideAttrs { doCheck = true; }
      ) self.packages.${system};

      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          python314
          ruff
        ];
      };
    };
}
