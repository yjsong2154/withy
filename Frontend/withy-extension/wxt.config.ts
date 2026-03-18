import { defineConfig } from 'wxt';

// wxt.config.ts: WXT 프로젝트의 전체 설정을 담당하는 파일입니다.
// https://wxt.dev/api/config.html 문서를 참고하세요.
export default defineConfig({
  // modules: 사용할 WXT 모듈을 정의합니다. 
  // 여기서는 React를 사용하기 위해 @wxt-dev/module-react를 추가했습니다.
  modules: ['@wxt-dev/module-react'],

  // manifest: 확장 프로그램의 권한과 속성을 정의하는 manifest.json 파일을 생성할 때 사용됩니다.
  manifest: {
    name: "WITHY Extension",
    permissions: ['storage', 'tabs', 'activeTab', 'scripting'],
    // host_permissions: 확장 프로그램이 접근할 수 있는 웹사이트 목록입니다.
    host_permissions: [
      '*://*.youtube.com/*',
      '*://*.netflix.com/*',
      'https://3.36.95.236.nip.io/*', // API & WebSocket Server
      '*://watchwithwithy.vercel.app/*',
      '*://localhost/*',
    ],
  },

  // Vite 설정: global 변수 polyfill
  vite: () => ({
    define: {
      global: 'globalThis',
    },
  }),
});
