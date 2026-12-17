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

      minotaur = pkgs.python3Packages.callPackage (
        {
          buildPythonPackage,
          fetchPypi,
          setuptools,
        }:
        buildPythonPackage rec {
          pname = "minotaur";
          version = "0.3.0";

          src = fetchPypi {
            inherit pname version;
            hash = "sha256-A17+m3lbt6YmCnQoxfYGft1/6mp0bfjFCNcS7nku5l8=";
          };

          pyproject = true;
          nativeBuildInputs = [ setuptools ];
        }
      ) { };
      python3 = pkgs.python3.withPackages (p: [
        minotaur
        p.aiofiles
        p.aiohttp
      ]);
    in
    {
      packages.${system}.default = pkgs.callPackage (
        {
          stdenv,
          writeShellScript,
          python3,
          ty,
          ruff,
        }:
        stdenv.mkDerivation (final: {
          inherit system pname version;
          src = ./.;

          buildPhase =
            let
              wrapper = writeShellScript "wile" ''
                "${python3}/bin/python3" ${./main.py} $@
              '';
            in
            ''
              runHook preBuild

              mkdir -p "$out/bin"
              cp ${wrapper} "$out/bin/wile"

              runHook postBuild
            '';

          nativeCheckInputs = [
            python3
            ty
            ruff
          ];
          checkPhase = ''
            runHook preCheck
            ty check
            ruff format --check
            runHook postCheck
          '';
        })
      ) { inherit python3; };

      checks.${system} = builtins.mapAttrs (
        name: pkg: pkg.overrideAttrs { doCheck = true; }
      ) self.packages.${system};

      devShells.${system}.default = pkgs.mkShell {
        packages = (
          with pkgs;
          [
            ruff
            ty
          ]
          ++ [ python3 ]
        );
      };
    };
}
