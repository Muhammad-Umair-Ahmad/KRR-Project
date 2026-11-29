import { fileURLToPath } from 'node:url';
import { defineConfig, mergeConfig } from 'vitest/config';
import viteConfig from './vite.config';
// The headless scene renderer loads Three through CommonJS. Match that instance
// in tests; production keeps Vite's normal, tree-shaken ESM build.
export default mergeConfig(viteConfig,defineConfig({resolve:{alias:[{find:/^three$/,replacement:fileURLToPath(new URL('./node_modules/three/build/three.cjs',import.meta.url))}]}}));
