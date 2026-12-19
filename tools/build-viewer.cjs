// Optional maintainer build. The installed skill uses the checked-in runtime.
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const packages=path.resolve(process.argv[2]||path.join(root,'node_modules'));
const esbuild=require(path.join(packages,'esbuild'));
const three=path.join(packages,'three');
if(require(path.join(three,'package.json')).version!=='0.180.0'||esbuild.version!=='0.25.9')
  throw new Error('Use three 0.180.0 and esbuild 0.25.9');
const license=fs.readFileSync(path.join(three,'LICENSE'),'utf8').trim();
const source=[
  "export {Scene,PerspectiveCamera,WebGLRenderer,SRGBColorSpace,MeshStandardMaterial,DoubleSide,",
  " HemisphereLight,DirectionalLight,AnimationMixer,LoopOnce,Vector3,Box3,LoadingManager} from 'three';",
  "export {OrbitControls} from 'three/addons/controls/OrbitControls.js';",
  "export {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';"
].join('\n');
const build=esbuild.buildSync({
  stdin:{contents:source,resolveDir:path.dirname(packages)},
  nodePaths:[packages],write:false,platform:'browser',format:'iife',globalName:'Atelier3D',
  minify:true,bundle:true,legalComments:'inline',target:'es2020',
  banner:{js:'/*! Three.js r180 · OrbitControls · GLTFLoader\n'+license+'\n*/'}
});
// Remove trailing blanks from the embedded shader sources.
const code=build.outputFiles[0].text.replace(/[ \t]+$/gm,'');
fs.writeFileSync(path.join(root,'assets','three-atelier.min.js'),code);
