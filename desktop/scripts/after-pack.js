// Copy the bundled runtime into the packaged application before installers are made.
//
// * electron-builder never copies folders named node_modules through extraResources, but the
//   Next.js standalone server needs its own;
// * the Python runtime holds tens of thousands of files, which electron-builder copies in parallel
//   and which exceeds the open-file limit on macOS (EMFILE). A sequential copy here avoids both.
"use strict";
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const BUILD = path.join(__dirname, "..", "build");

function copy(src, dst) {
  if (!fs.existsSync(src)) throw new Error(`missing ${src}: run scripts/prepare.py first`);
  fs.rmSync(dst, { recursive: true, force: true });
  fs.cpSync(src, dst, { recursive: true, verbatimSymlinks: true });
  console.log(`  • copied ${path.relative(BUILD, src)} into ${dst}`);
}

exports.default = async function afterPack(context) {
  const resources =
    context.electronPlatformName === "darwin"
      ? path.join(context.appOutDir, `${context.packager.appInfo.productFilename}.app`, "Contents", "Resources")
      : path.join(context.appOutDir, "resources");
  copy(path.join(BUILD, "python"), path.join(resources, "python"));
  copy(path.join(BUILD, "backend"), path.join(resources, "backend"));
  copy(path.join(BUILD, "web", "node_modules"), path.join(resources, "web", "node_modules"));
  for (const f of ["python", "backend/app/desktop.py", "web/server.js", "web/node_modules/next/package.json"]) {
    if (!fs.existsSync(path.join(resources, f))) throw new Error(`packaging incomplete: ${f} missing`);
  }
  if (context.electronPlatformName === "darwin") {
    // Ad-hoc signature (no Apple Developer certificate yet). Apple silicon refuses to run unsigned
    // code, and electron-builder's own signer opens every file at once (EMFILE on 40,000 files).
    // The bundled Python and PyTorch libraries already carry their linker signatures.
    const appPath = path.join(context.appOutDir, `${context.packager.appInfo.productFilename}.app`);
    execFileSync("codesign", ["--force", "--deep", "--sign", "-", appPath], { stdio: "inherit" });
    execFileSync("codesign", ["--verify", "--verbose=1", appPath], { stdio: "inherit" });
    console.log(`  • ad-hoc signed ${appPath}`);
  }
};
