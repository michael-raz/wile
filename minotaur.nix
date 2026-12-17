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
