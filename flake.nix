{
  description = "Rattle reference migration lab";
  inputs.toolkit.url = "github:ducks/rewrite-in-rattle/300d0bc6ae16853f44b4f51731daf72f05d1d17f";
  outputs = { self, toolkit }:
    let
      system = "x86_64-linux";
      pkgs = toolkit.inputs.nixpkgs.legacyPackages.${system};
      tools = toolkit.packages.${system};
      deps = [ pkgs.stdenv.cc pkgs.ruff pkgs.rustc tools.default tools.antt pkgs.python3 pkgs.gnumake pkgs.coreutils pkgs.bazelisk pkgs.time pkgs.git ];
      env = { RATTLE_ROOT = tools.upstream; TOOLKIT = toolkit.outPath; };
    in {
      devShells.${system}.default = pkgs.mkShell (env // { packages = deps; });
      checks.${system}.lab = pkgs.runCommand "lab" (env // { nativeBuildInputs = deps; }) ''
        # The structure tests build local binaries under target/.
        cp -R ${self} lab
        chmod u+w lab
        cd lab
        make check
        touch $out
      '';
    };
}
