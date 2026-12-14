/* 404 页独立于首页脚本：按路径前缀定语言档，并提供语言切换。
   单独放一个外部文件而不是内联脚本：站点的 CSP 只放行哈希过的内联脚本，
   外部脚本走 'self' 即可，不必为每处内联脚本维护哈希。 */
(function () {
  /* 三档语言与首页一致：中文 → 中英对照 → 英文 → 中文。
     语言钮是个真链接：无 JS 时点下去就是一次普通跳转。 */
  var LANGS = ['zh', 'both', 'en'];
  var URLS = { zh: '/', both: '/zh-en/', en: '/en/' };

  /* 404 可能是在 /en/ 或 /zh-en/ 下的缺失路径上触发的：按路径前缀定档 */
  function pathLang() {
    var seg = (location.pathname.split('/')[1] || '').toLowerCase();
    return seg === 'en' ? 'en' : (seg === 'zh-en' ? 'both' : 'zh');
  }

  function apply() {
    var mode = pathLang();
    if (window.PLIB_I18N_APPLY) window.PLIB_I18N_APPLY(mode);
    /* 「回到提示词库」这个按钮要跟着当前档位走：
       英文档的 404 上写着 "Back to the prompt library"，点下去却落到
       中文首页（href 写死在 HTML 里），等于把英文用户送回中文站。 */
    var home = document.querySelector('.box .btn');
    if (home) home.setAttribute('href', URLS[mode]);
  }

  apply();

  var btn = document.getElementById('btn-language');
  if (btn) btn.addEventListener('click', function (ev) {
    /* 有 JS 时本地切档：404 页的文案不多，重画一遍比整页跳转轻。
       地址栏同步换成下一档的地址。 */
    ev.preventDefault();
    var next = LANGS[(LANGS.indexOf(pathLang()) + 1) % LANGS.length];
    var url = new URL(URLS[next], location.href);
    url.search = location.search;
    url.hash = location.hash;
    if (window.PLIB_I18N_APPLY) window.PLIB_I18N_APPLY(next);
    var home = document.querySelector('.box .btn');
    if (home) home.setAttribute('href', URLS[next]);
    history.replaceState(null, '', url.pathname + url.search + url.hash);
  });
})();
