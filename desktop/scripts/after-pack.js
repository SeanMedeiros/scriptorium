// Copy the bundled runtime into the packaged application before installers are made.
//
// * electron-builder never copies folders named node_modules through extraResources, but the
//   Next.js standalone server needs its own;
// * the Python runtime holds tens of thousands of files, which electron-builder copies in parallel
//   and which exceeds the open-file limit on macOS (EMFILE). A sequential copy here avoids both.
"use strict";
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
};
