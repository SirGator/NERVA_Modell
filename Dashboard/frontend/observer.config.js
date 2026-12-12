import {defineConfig} from 'vite';

export default defineConfig({
  base: './',
  build: {
    outDir: '../observer-dist',
    emptyOutDir: true,
    rolldownOptions: {input: 'observer.html'},
  },
});
