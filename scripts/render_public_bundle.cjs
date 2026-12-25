const fs = require('node:fs');
const path = require('node:path');

function stagePublic(source, destination, link = fs.linkSync) {
  const io = {linkedFiles: 0, linkedBytes: 0, copiedFiles: 0, copiedBytes: 0};
  function stage(dir, out) {
    fs.mkdirSync(out, {recursive: true});
    for (const entry of fs.readdirSync(dir, {withFileTypes: true})) {
      const from = path.join(dir, entry.name), to = path.join(out, entry.name);
      if (entry.isDirectory()) {
        stage(from, to);
      } else if (entry.isFile()) {
        const bytes = fs.statSync(from).size;
        try {
          link(from, to);
          io.linkedFiles++;
          io.linkedBytes += bytes;
        } catch (error) {
          if (!['EXDEV', 'EPERM', 'ENOTSUP', 'EOPNOTSUPP', 'EMLINK'].includes(error.code)) throw error;
          fs.copyFileSync(from, to, fs.constants.COPYFILE_EXCL);
          io.copiedFiles++;
          io.copiedBytes += bytes;
        }
      } else {
        throw new Error(`Public inputs must be regular files and directories: ${from}`);
      }
    }
  }
  if (!fs.lstatSync(source).isDirectory()) throw new Error(`Invalid public directory: ${source}`);
  stage(source, destination);
  return io;
}

async function prepareBundle(bundle, {entryPoint, publicDir, bundleDir}) {
  const source = path.resolve(publicDir);
  const parent = path.dirname(path.resolve(bundleDir));
  const relative = path.relative(source, parent);
  if (!relative || (relative !== '..' && !relative.startsWith('..'+path.sep) && !path.isAbsolute(relative))) {
    throw new Error('A render bundle must stay outside its canonical public inputs.');
  }
  const scratch = fs.mkdtempSync(path.join(parent, '.remotion-run-'));
  const dispose = () => fs.rmSync(scratch, {recursive: true, force: true, maxRetries: 3, retryDelay: 100});
  try {
    // Remotion's symlinkPublicDir option is disabled on Windows.
    const serveUrl = await bundle({entryPoint, outDir: path.join(scratch, 'bundle'), publicDir: path.join(scratch, 'no-public-copy')});
    const assetIO = stagePublic(source, path.join(serveUrl, 'public'));
    return {serveUrl, assetIO, dispose};
  } catch (error) {
    dispose();
    throw error;
  }
}

module.exports = {prepareBundle, stagePublic};
