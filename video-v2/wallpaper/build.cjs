const fs=require('fs'),path=require('path'),project=path.resolve(__dirname,'../node_modules');
const esbuild=require('esbuild');
process.chdir(__dirname);
esbuild.buildSync({stdin:{contents:fs.readFileSync('entry.tsx','utf8').replace('// AURORA_COMPONENT',fs.readFileSync('aurora.inc','utf8')),loader:'tsx',resolveDir:__dirname},alias:{remotion:path.resolve('compat.tsx')},nodePaths:[project],bundle:true,minify:true,platform:'browser',define:{'process.env.NODE_ENV':'"production"'},outfile:path.resolve('background.js')});
