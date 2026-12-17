{
  buildPythonApplication,
  hatchling,

  aiofiles,
  aiohttp,
  minotaur,

  ty,
  ruff,
}:
buildPythonApplication (final: {
  pname = "wile";
  version = "0.1.0";

  src = ./.;

  pyproject = true;
  nativeBuildInputs = [
    hatchling
  ];

  dependencies = [
    aiofiles
    aiohttp
    minotaur
  ];

  nativeCheckInputs = [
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
