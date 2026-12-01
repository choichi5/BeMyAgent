import react from '@vitejs/plugin-react';
import {defineConfig} from 'vite';

// 빌드 결과는 파이썬 서버가 그대로 보여 준다(src/web, 저장소에 함께 올린다). 파일 이름을 고정해야 서버의 목록과 맞는다.
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: '../src/web',
    emptyOutDir: true,
    assetsDir: '',
    modulePreload: {polyfill: false}, // 인라인 스크립트가 생기지 않게 (CSP)
    chunkSizeWarningLimit: 1500,
    rolldownOptions: {
      output: {
        entryFileNames: 'app.js',
        assetFileNames: info => (info.names?.[0]?.endsWith('.css') ? 'app.css' : '[name][extname]'),
      },
    },
  },
});
