// electron-builder never copies folders named node_modules through extraResources, but the Next.js
// standalone server needs its own. Copy them into the packaged app before installers are made.
"use strict";
const fs = require("node:fs");
const path = require("node:path");

exports.default = async function afterPack(context) {
  const resources =
    context.electronPlatformName === "darwin"
      ? path.join(context.appOutDir, `${context.packager.appInfo.productFilename}.app`, "Contents", "Resources")
      : path.join(context.appOutDir, "resources");
  const src = path.join(__dirname, "..", "build", "web", "node_modules");
  const dst = path.join(resources, "web", "node_modules");
  if (!fs.existsSync(src)) throw new Error(`missing ${src}: run scripts/prepare.py first`);
  fs.cpSync(src, dst, { recursive: true, dereference: true });
  if (!fs.existsSync(path.join(dst, "next", "package.json"))) throw new Error("node_modules copy failed");
  console.log(`  • copied web/node_modules into ${dst}`);
};
