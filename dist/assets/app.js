/* ==========================================================================
   提示词库 — 前端交互
   数据内联，所有个人状态仅写入 localStorage。
   ========================================================================== */
(function () {
  'use strict';

  var DATA = JSON.parse(document.getElementById('prompt-data').textContent);
  var LS = {
    fav: 'plib.fav.v1', used: 'plib.used.v1', custom: 'plib.custom.v1',
    opts: 'plib.opts.v1', theme: 'plib.theme.v1', sort: 'plib.sort.v1'
  };
  var PAGE_SIZE = 24;

  var store = {
    get: function (k, d) {
      try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; }
      catch (e) { return d; }
    },
    set: function (k, v) {
      try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* 隐私模式或空间不足 */ }
    }
  };

  function isRecord(value) {
    return !!value && typeof value === 'object' && !Array.isArray(value);
  }

  /* 自定义条目存在本机 localStorage 里，可能被手改坏（缺字段、写成 null、
     甚至塞进一个数组）。这些条目在各处都被直接取字段用，
     一条坏数据就能让「新建」按钮抛错、弹窗打不开。
     读进来时先筛一遍：形状不对的直接丢掉，其余的补齐缺的字段。 */
  function sanitizeCustom(list) {
    if (!Array.isArray(list)) return [];
    var out = [];
    list.forEach(function (c) {
      if (!isRecord(c)) return;
      if (typeof c.id !== 'string' || !c.id) return;
      if (typeof c.title !== 'string' || !c.title.trim()) return;
      if (typeof c.content !== 'string' || !c.content.trim()) return;
      out.push({
        id: c.id,
        title: c.title,
        content: c.content,
        short: typeof c.short === 'string' ? c.short : '',
        note: typeof c.note === 'string' ? c.note : '',
        category: typeof c.category === 'string' ? c.category : '',
        tags: Array.isArray(c.tags) ? c.tags.filter(function (t) { return typeof t === 'string'; }) : []
      });
    });
    return out;
  }

  /* 以 id 为键的表一律用无原型的对象：
     普通对象自带 constructor / toString / valueOf 这些键，
     取 state.fav['constructor'] 会拿到函数（真值），
     于是一条根本没被收藏过的提示词会被算进收藏数，
     导入时 id 恰是 'constructor' 的条目也会被当成重复而丢掉。 */
  function plainMap(value) {
    var out = Object.create(null);
    if (isRecord(value)) {
      Object.keys(value).forEach(function (k) { out[k] = value[k]; });
    }
    return out;
  }

  var savedSort = store.get(LS.sort, 'default');
  var savedCustom = store.get(LS.custom, []);
  var savedFav = store.get(LS.fav, {});
  var savedUsed = store.get(LS.used, {});
  var savedOpts = store.get(LS.opts, {});
  if (!isRecord(savedOpts)) savedOpts = {};
  var savedPrefix = typeof savedOpts.prefix === 'string' ? savedOpts.prefix : (savedOpts.loop ? '/loop' : '');
  /* 多选版曾存 blocks 数组：回退单选时取第一个勾选的块，自定义文本不受影响 */
  var savedBlock = typeof savedOpts.block === 'string' ? savedOpts.block
    : (Array.isArray(savedOpts.blocks) && typeof savedOpts.blocks[0] === 'string' ? savedOpts.blocks[0] : '');
  var state = {
    cat: 'all',
    q: '',
    prevCat: '',   /* 搜索接管范围之前所在的那一档：清空搜索时还回去 */
    tag: '',   /* 标签筛选：与范围（分类 / 收藏 / 自定义）叠加的一层，单选 */
    lang: currentLang(),
    usedSort: savedSort === 'used',
    fav: plainMap(savedFav),
    used: plainMap(savedUsed),
    custom: sanitizeCustom(savedCustom),
    opts: {
      prefix: savedPrefix,
      block: savedBlock,
      customPrefix: typeof savedOpts.customPrefix === 'string' ? savedOpts.customPrefix : '',
      customBlock: typeof savedOpts.customBlock === 'string' ? savedOpts.customBlock : ''
    },
    editing: null,
    focusIndex: -1,
    focusId: null,   /* 当前选中的卡片 id：重绘后按它把焦点找回来 */
    limit: PAGE_SIZE
  };
  /* 「全部提示词」页随机序的种子：每次打开页面随机一副，页内保持不变，
     只有点「换一批」才换——否则从分类页返回时顺序全变，找不回刚才看到的位置 */
  var browseSeed = (Math.random() * 0xffffffff) >>> 0;

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var elSearch = $('#search'), elSearchClear = $('#search-clear'), elSearchKbd = $('.search-kbd');
  var elGrid = $('#grid'), elNav = $('#cat-nav'), elEmpty = $('#empty');
  var elStat = $('#stat-count'), elContext = $('#current-context');
  var elToast = $('#toast'), elSidebar = $('#sidebar'), elBackdrop = $('#sidebar-backdrop');
  var elBlock = $('#opt-block'), elPrefix = $('#opt-prefix'), elCopyPanel = $('#copy-panel');
  var elPrefixCustom = $('#opt-prefix-custom'), elBlockCustom = $('#opt-block-custom');
  var elExportPanel = $('#export-panel');
  var elModal = $('#modal'), elHelp = $('#help');
  var elLoadMore = $('#load-more');
  var elFilterBar = $('#filter-bar');
  var elTop = $('#btn-top');

  var index = Object.create(null);
  var categories = [];
  var blockList = [];
  var lastFocused = null;
  var pendingRevealId = null;  /* 弹窗内导入时暂缓定位，关闭弹窗后再滚动背景 */
  var toastTimer;
  var searchTimer;

  /* ---------- 文案 ---------- */
  /* 三档语言：zh 中文、both 中英并列（中文在前，英文在后）、en 英文。
     循环顺序与站点另一处一致：中文 → 中英对照 → 英文 → 中文。 */
  var LANGS = ['zh', 'both', 'en'];
  var LANG_LABEL = {
    zh: { full: '中文', short: '中文', title: '中文: Switch to Chinese' },
    both: { full: '中文/EN', short: '中英', title: '中文/EN: 中英对照 · Bilingual' },
    en: { full: 'EN', short: 'EN', title: 'EN: Switch to English' }
  };
  /* 各档的目录（相对站点根）：中文在根目录，另两档各在子目录里。 */
  var LANG_DIR = { zh: '', both: 'zh-en/', en: 'en/' };

  function isBoth() { return state.lang === 'both'; }

  function nextLang() {
    return LANGS[(LANGS.indexOf(state.lang) + 1) % LANGS.length];
  }

  /* 当前档位由文档自带（构建时按页面写入 data-lang）：地址即状态，
     不另存本机记忆，也不怕刷新后与地址栏对不上。 */
  function currentLang() {
    var v = document.documentElement.getAttribute('data-lang');
    return (v === 'en' || v === 'both') ? v : 'zh';
  }

  /* 语言钮指向的下一档：地址按当前页所在目录算（中文页在根目录，
     另两档在子目录里），离线打开（file://）要补上 index.html。 */
  function langHref(lang) {
    var base = state.lang === 'zh' ? '' : '../';
    return base + LANG_DIR[lang] + (location.protocol === 'file:' ? 'index.html' : '');
  }

  /* 语言钮：写的是「点下去是哪一版」，用对方的语言写（中文 / 中文/EN / EN）。
     窄屏放不下「中文/EN」时换成短称「中英」，title 与 aria-label 始终是全称。 */
  function applyLangToggle() {
    var btn = $('#btn-language');
    if (!btn) return;
    var next = nextLang();
    var label = LANG_LABEL[next];
    btn.setAttribute('href', langHref(next));
    btn.setAttribute('lang', next === 'en' ? 'en' : 'zh-Hans');
    btn.setAttribute('title', label.title);
    btn.setAttribute('aria-label', label.title);
    var full = btn.querySelector('.lg-full');
    var short = btn.querySelector('.lg-short');
    if (full) full.textContent = label.full;
    if (short) short.textContent = label.short;
  }

  /* 换语言是整页跳转，读到哪一屏要接得上：跳转前把滚动位置存一下，
     新页面画完再放回去。sessionStorage 只在本标签页活着，
     并且只认 30 秒内的那一次（免得别的标签页复制过来后误恢复）。 */
  function saveScrollForLangSwitch() {
    try {
      sessionStorage.setItem('plib.scroll', JSON.stringify({ y: window.scrollY, t: Date.now() }));
    } catch (e) { /* 隐私模式写不了就算了 */ }
  }

  function restoreScrollAfterLangSwitch() {
    try {
      var raw = sessionStorage.getItem('plib.scroll');
      sessionStorage.removeItem('plib.scroll');
      if (!raw) return;
      var data = JSON.parse(raw);
      if (!data || Date.now() - data.t > 30000) return;
      if (data.y > 0) window.scrollTo(0, data.y);
    } catch (e) { /* 读不到就算了 */ }
  }

  /* 标题类文案：双语档中英并列（对照页的标题是双语并排的），
     单语档只出一种语言。 */
  function titleText(key) {
    if (state.lang !== 'both') return t(key);
    var zh = tIn('zh', key), en = tIn('en', key);
    return en && en !== zh ? zh + ' ' + en : zh;
  }

  /* 取某个档位的纯文本：中文是源文案，英文从独立字典取值，缺键回退中文，
     参数统一用 {name} 替换。 */
  function tIn(lang, key, vars) {
    var table = window.PLIB_I18N || {};
    var value = lang === 'en' && Object.prototype.hasOwnProperty.call(table, key) ? table[key] : key;
    if (vars) Object.keys(vars).forEach(function (name) {
      /* 用函数形式替换：字符串形式的替换里 $&、$`、$' 有特殊含义，
         分类名里出现这些符号会被吞掉或错位。 */
      value = value.replace(new RegExp('\\{' + name + '\\}', 'g'), function () { return String(vars[name]); });
    });
    return value;
  }

  /* 当前档位的纯文本：双语档以中文为主，英文另摆一段（见 tb / biValue）。 */
  function t(key, vars) {
    return tIn(state.lang === 'en' ? 'en' : 'zh', key, vars);
  }

  /* 转义文案模板并填变量：模板本身转义；变量是字符串就转义，
     {html: '…'} 原样插入（自己拼的标记，如 <b>），{zh, en} 按档位取值。 */
  function escTemplate(tpl, vars, lang) {
    if (!vars) return esc(tpl);
    var names = [];
    var text = tpl;
    Object.keys(vars).forEach(function (name) {
      var token = '\u0001' + names.length + '\u0001';
      names.push(name);
      text = text.split('{' + name + '}').join(token);
    });
    return esc(text).replace(/\u0001(\d+)\u0001/g, function (m, i) {
      var v = vars[names[+i]];
      if (v && typeof v === 'object') {
        if (typeof v.html === 'string') return v.html;
        if (typeof v.zh === 'string') return esc(String(lang === 'en' && v.en != null ? v.en : v.zh));
      }
      return esc(String(v));
    });
  }

  /* 字典文案在当前档位下的 HTML：双语档中文在前、英文在后。 */
  function tb(key, vars) {
    var table = window.PLIB_I18N || {};
    var hasEn = Object.prototype.hasOwnProperty.call(table, key);
    if (state.lang !== 'both') {
      return escTemplate(state.lang === 'en' && hasEn ? table[key] : key, vars, state.lang);
    }
    var zh = escTemplate(key, vars, 'zh');
    var en = hasEn ? escTemplate(table[key], vars, 'en') : '';
    if (!en || en === zh) return zh;
    return '<span class="bi-zh">' + zh + '</span><span class="bi-en" lang="en">' + en + '</span>';
  }

  /* 属性（aria-label / title）里的文案：双语档写成「中文 / English」。 */
  function ta(key, vars) {
    if (state.lang !== 'both') return t(key, vars);
    var zh = tIn('zh', key, vars);
    var en = tIn('en', key, vars);
    return en && en !== zh ? zh + ' / ' + en : zh;
  }

  /* 纯文本的双语并列：<option>、状态行这类放不下标记的地方用。 */
  function biPlain(zh, en) {
    if (state.lang === 'en') return en || zh;
    if (state.lang === 'both' && en && en !== zh) return zh + ' / ' + en;
    return zh;
  }

  /* 库内文字在当前档位下的 HTML：单语档只出一种，双语档中文在前英文在后。 */
  function biValue(zh, en) {
    if (state.lang === 'en') return esc(en || zh);
    if (state.lang === 'both' && en && en !== zh) {
      return '<span class="bi-zh">' + esc(zh) + '</span><span class="bi-en" lang="en">' + esc(en) + '</span>';
    }
    return esc(zh);
  }

  /* 字典键在当前档位下的 HTML：中文是键本身，英文取自字典。 */
  function biKey(key) {
    return biValue(key, tIn('en', key));
  }

  /* 带搜索高亮的库内文字：中文在前，英文在后（block 为真时英文另起一段）。 */
  function biHl(zh, en, terms, block) {
    if (state.lang === 'en') return hl(en || zh, terms);
    var out = hl(zh, terms);
    if (state.lang === 'both' && en && en !== zh) {
      out += '<span class="bi-en' + (block ? ' bi-en-block' : '') + '" lang="en">' + hl(en, terms) + '</span>';
    }
    return out;
  }

  /* 卡片上的备注：英文档有英文译文就显示译文（没有就退回原文），
     中英对照档两版都摆出来。 */
  function cardNoteHtml(p, terms) {
    var zh = p.note || '';
    var en = pTextEn(p, 'note');
    if (!zh && !en) return '';
    var text;
    if (state.lang === 'en') {
      text = hl(en || zh, terms);
    } else if (state.lang === 'both') {
      text = zh ? '<span class="bi-zh">' + hl(zh, terms) + '</span>' : '';
      if (en) text += '<span class="bi-en" lang="en">' + hl(en, terms) + '</span>';
    } else {
      text = hl(zh, terms);
    }
    return text ? '<p class="card-note">' + tb('备注：') + text + '</p>' : '';
  }

  function pText(p, key) {
    var translated = state.lang === 'en' && p.en && p.en[key];
    return typeof translated === 'string' ? translated : (p[key] || '');
  }

  /* 英文版：没有译文时留空，并列显示时不重复摆一遍中文。 */
  function pTextEn(p, key) {
    var en = p.en && p.en[key];
    return typeof en === 'string' && en.trim() ? en : '';
  }

  function pTags(p) {
    return state.lang === 'en' && p.en && Array.isArray(p.en.tags) ? p.en.tags : (p.tags || []);
  }

  function pTagsEn(p) {
    return p.en && Array.isArray(p.en.tags) ? p.en.tags : [];
  }

  function catTextEn(c, key) {
    var en = c.en && c.en[key];
    if (typeof en === 'string' && en.trim()) return en;
    /* 自建分类没有自己的英文名与英文说明，说明走界面字典 */
    if (c.customCategory && key === 'desc') return tIn('en', c.desc || '');
    return '';
  }

  function sectionTextEn(name) {
    var sections = DATA.en && DATA.en.sections;
    if (sections && sections[name]) return sections[name];
    /* 「我的分类」这类自建分区不在 sections.json 里，英文走界面字典 */
    return tIn('en', name);
  }

  function icon(name) {
    return '<svg aria-hidden="true"><use href="#i-' + name + '"></use></svg>';
  }

  /* 只为三个固定入口保留图标；普通分类统一使用纯文字。 */
  var SIDEBAR_ICONS = { all: '✦', fav: '★', custom: '✚' };

  /* ---------- 数据模型 ---------- */
  function buildModel() {
    haystackCache = Object.create(null);   /* 条目改了（新增、编辑、导入）搜索文本要重算 */
    categories = DATA.categories.map(function (c) {
      var en = DATA.en && DATA.en.categories && DATA.en.categories[c.id];
      return Object.assign({}, c, { en: en || null, prompts: c.prompts.slice() });
    });

    /* 未分类的自定义条目归入内部兜底分类：只从侧栏「自定义」入口看，
       不在侧栏「我的分类」与「全部提示词」分组里单列；条目真带了自建分类名才建侧栏分类。 */
    var internal = {
      id: 'custom-我的自定义', name: '我的自定义', prompts: [], internal: true
    };

    state.custom.forEach(function (raw) {
      if (!raw || typeof raw.id !== 'string' || typeof raw.title !== 'string' ||
          typeof raw.content !== 'string' || !raw.id || !raw.title.trim() || !raw.content.trim()) return;
      /* 与库内 id 撞车的自建数据直接跳过：下面建索引时它会顶掉官方条目，
         官方那条在列表里凭空消失，自建那条还会在两个分类里各出现一次。
         正常路径（新建与导入）都会拦掉这种 id，这里兜住手改过的旧数据。 */
      if (isLibraryId(raw.id)) return;
      /* 读路径也要过一遍 safeCustomCategory：新建与导入时都拦过与库内分类
         同名的自建分类，手改过的旧数据（localStorage）却能绕过，
         结果自建条目被并进官方分类——它会出现在那个分类页与全库目录里，
         还占着官方的条目数。 */
      var catName = safeCustomCategory(raw.category);
      var target = catName === '我的自定义' ? internal :
        categories.filter(function (c) { return c.name === catName; })[0];
      if (!target) {
        target = {
          id: 'custom-' + catName, name: catName,
          desc: '自己创建的提示词分类', section: '我的分类', order: 90, prompts: [], customCategory: true
        };
        categories.push(target);
      }
      target.prompts.push(Object.assign({}, raw, {
        custom: true, category: catName,
        short: typeof raw.short === 'string' ? raw.short : '',
        note: typeof raw.note === 'string' ? raw.note : '',
        tags: Array.isArray(raw.tags) ? raw.tags.filter(function (t) { return typeof t === 'string'; }) : []
      }));
    });

    /* 兜底分类只作数据归属（进搜索、收藏、计数与「自定义」页），不进侧栏分类列表 */
    if (internal.prompts.length) categories.push(internal);

    index = Object.create(null);
    categories.forEach(function (c) {
      c.prompts.forEach(function (p) {
        /* 同一个 id 只留一条：库内条目先建索引，后来的自建条目不再覆盖它 */
        if (index[p.id]) return;
        /* 兜底分类的条目在卡片徽标上就写「自定义」，与侧栏「自定义」入口一致 */
        var zhName = c.internal ? '自定义' : (c.name || '');
        var enName = c.internal ? tIn('en', '自定义') : catTextEn(c, 'name');
        var badge = state.lang === 'en' ? (enName || zhName) : zhName;
        var en = DATA.en && DATA.en.prompts && DATA.en.prompts[p.id];
        index[p.id] = Object.assign({}, p, { en: en || null, catId: c.id, catName: badge, catNameEn: enName });
      });
    });

    if (state.cat !== 'all' && state.cat !== 'fav' && state.cat !== 'custom' &&
        !categories.some(function (c) { return c.id === state.cat; })) {
      state.cat = 'all';
    }
  }

  function allPrompts() {
    var out = [];
    var seen = Object.create(null);
    categories.forEach(function (c) {
      c.prompts.forEach(function (p) {
        /* 同 id 只出一张卡：自建条目与库内条目撞车时不重复计数 */
        if (!index[p.id] || seen[p.id]) return;
        seen[p.id] = true;
        out.push(index[p.id]);
      });
    });
    return out;
  }

  function getCategory(id) {
    return categories.filter(function (c) { return c.id === id; })[0];
  }

  /* 库内条目的 id（不含用户自建条目）。判断「这是不是收藏导出文件」只能用库内 id：
     自建条目也会进 index，拿它去判会把「重复导入自定义」误报成「拿错了文件」。 */
  function isLibraryId(id) {
    return DATA.categories.some(function (c) {
      return c.prompts.some(function (p) { return p.id === id; });
    });
  }

  /* ---------- 分类导航 ---------- */
  /* name 传 HTML（双语档里是「中文 + 英文」两段），desc 传纯文本（悬停提示）。 */
  function navLink(id, symbol, name, count, desc) {
    var on = state.cat === id;
    return '<button type="button" class="cat-link' + (on ? ' is-on' : '') + '" data-cat="' + esc(id) + '"' +
      (on ? ' aria-current="page"' : '') + (desc ? ' title="' + esc(desc) + '"' : '') + '>' +
      (symbol ? '<span class="ci" aria-hidden="true">' + esc(symbol) + '</span>' : '') +
      '<span class="cn">' + name + '</span><span class="cc">' + count + '</span></button>';
  }

  function renderNav() {
    var prompts = allPrompts();
    var visibleCats = categories.filter(function (c) { return !c.internal; });
    /* 引导区里的三个数字说的是这个库本身：用户自建的条目与自建分类不计入，
       否则本机攒了两条就变成 471 条，和 README 里写的条数对不上。 */
    $('#hero-total').textContent = DATA.categories.reduce(function (n, c) { return n + c.prompts.length; }, 0);
    $('#hero-cat').textContent = DATA.categories.length;
    $('#hero-section').textContent = (DATA.sections || []).length;
    var counts = {};
    prompts.forEach(function (p) { counts[p.catId] = (counts[p.catId] || 0) + 1; });
    var favCount = prompts.filter(function (p) { return state.fav[p.id]; }).length;
    var customCount = prompts.filter(function (p) { return p.custom; }).length;
    var html = '<div class="cat-group cat-group-primary">';
    html += navLink('all', SIDEBAR_ICONS.all, biKey('全部提示词'), prompts.length, ta('浏览所有分类'));
    html += navLink('fav', SIDEBAR_ICONS.fav, biKey('我的收藏'), favCount, ta('仅显示已收藏的提示词'));
    html += navLink('custom', SIDEBAR_ICONS.custom, biKey('自定义'), customCount, ta('仅显示你自己创建的提示词'));
    html += '</div>';

    var byId = {};
    visibleCats.forEach(function (c) { byId[c.id] = c; });
    /* 有自建分类时放在库内分区前，让用户先看到自己的分类。 */
    var extra = visibleCats.filter(function (c) {
      return !(DATA.sections || []).some(function (s) { return (s.categories || []).indexOf(c.id) >= 0; });
    });
    if (extra.length) {
      var extraTotal = extra.reduce(function (n, c) { return n + (counts[c.id] || 0); }, 0);
      html += '<section class="cat-group"><h2 class="cat-head">' + biKey('我的分类') + '<span class="sec-n">' + extraTotal + '</span></h2>';
      extra.forEach(function (c) {
        html += navLink(c.id, '', biValue(c.name || '', catTextEn(c, 'name')), counts[c.id] || 0, biPlain(c.desc || '', catTextEn(c, 'desc')));
      });
      html += '</section>';
    }

    (DATA.sections || []).forEach(function (sec) {
      var ids = sec.categories || [];
      if (!ids.length) return;
      var total = ids.reduce(function (n, id) { return n + (counts[id] || 0); }, 0);
      html += '<section class="cat-group"><h2 class="cat-head">' + biValue(sec.name, sectionTextEn(sec.name)) +
        '<span class="sec-n">' + total + '</span></h2>';
      ids.forEach(function (id) {
        var c = byId[id];
        if (c) html += navLink(c.id, '', biValue(c.name || '', catTextEn(c, 'name')), counts[c.id] || 0, biPlain(c.desc || '', catTextEn(c, 'desc')));
      });
      html += '</section>';
    });
    elNav.innerHTML = html;
    syncNav();
  }

  function syncNav() {
    $$('.cat-link', elNav).forEach(function (a) {
      var on = a.dataset.cat === state.cat;
      a.classList.toggle('is-on', on);
      if (on) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    var favActive = state.cat === 'fav';
    $('#btn-fav').setAttribute('aria-pressed', favActive ? 'true' : 'false');
    $('#btn-fav').setAttribute('aria-label', ta(favActive ? '返回全部提示词' : '查看我的收藏'));
    $('#btn-fav').title = ta(favActive ? '返回全部提示词' : '查看我的收藏');
  }

  /* 搜索用的正文：双语档里中英文都进搜索，英文词也能搜到条目。 */
  function pSearchText(p) {
    var parts = [pText(p, 'title'), pText(p, 'content'), pText(p, 'short')];
    if (isBoth()) {
      parts.push(pTextEn(p, 'title'), pTextEn(p, 'content'), pTextEn(p, 'short'));
    }
    return parts.join(' ');
  }

  function pSearchTags(p) {
    var tags = pTags(p).slice();
    if (isBoth()) {
      pTagsEn(p).forEach(function (tag) { if (tags.indexOf(tag) < 0) tags.push(tag); });
    }
    return tags;
  }

  /* 搜索用的整条文本：标题、正文、简洁表达、标签、分类名与备注都拼进去。
     每次输入都要对全库 715 条各扫一遍，字符串不缓存就是重复劳动；
     缓存键带上语言档位，换档时自然失效。 */
  var haystackCache = Object.create(null);
  function searchHaystack(p) {
    var key = p.id + '|' + state.lang;
    var hit = haystackCache[key];
    if (hit === undefined) {
      hit = (pSearchText(p) + ' ' +
        pSearchTags(p).join(' ') + ' ' + p.catName + ' ' + (p.catNameEn || '') + ' ' + (p.note || '')).toLowerCase();
      haystackCache[key] = hit;
    }
    return hit;
  }

  /* ---------- 搜索、排序与渲染 ---------- */
  function queryTerms() {
    /* 关键词也可能是 constructor、toString 等对象原型字段名；
       普通对象会把它们误判为「已经见过」，导致整个搜索词被吞掉。 */
    var seen = Object.create(null);
    /* 不截断：早先只取前 12 个词，第 13 个词既不参与匹配也不高亮，
       结果与输入框里写的字对不上，像搜索坏了。
       词数由输入框自身的 maxlength 兜着（见 src/index.html），不靠这里悄悄丢。 */
    return state.q.trim().toLowerCase().split(/\s+/).filter(function (t) {
      if (!t || seen[t]) return false;
      seen[t] = true;
      return true;
    });
  }

  function relevance(p, terms) {
    var title = pText(p, 'title').toLowerCase();
    var tags = pSearchTags(p).join(' ').toLowerCase();
    var short = pText(p, 'short').toLowerCase();
    var content = pText(p, 'content').toLowerCase();
    var cat = p.catName.toLowerCase();
    var score = 0;
    terms.forEach(function (t) {
      if (title === t) score += 100;
      else if (title.indexOf(t) === 0) score += 35;
      else if (title.indexOf(t) >= 0) score += 24;
      if (tags.split(' ').indexOf(t) >= 0) score += 15;
      else if (tags.indexOf(t) >= 0) score += 9;
      if (cat.indexOf(t) >= 0) score += 6;
      if (short.indexOf(t) >= 0) score += 5;
      if (content.indexOf(t) >= 0) score += 2;
    });
    return score;
  }

  function filtered() {
    var list = allPrompts();
    var terms = queryTerms();
    /* 搜索默认全局：有搜索词时忽略分类范围，在全部条目里找；
       没有搜索词时才按当前分类（含收藏、自定义）过滤。 */
    if (!terms.length) {
      if (state.cat === 'fav') list = list.filter(function (p) { return state.fav[p.id]; });
      else if (state.cat === 'custom') list = list.filter(function (p) { return p.custom; });
      else if (state.cat !== 'all') list = list.filter(function (p) { return p.catId === state.cat; });
    }

    if (terms.length) {
      list = list.filter(function (p) {
        var haystack = searchHaystack(p);
        return terms.every(function (t) { return haystack.indexOf(t) >= 0; });
      });
    }

    /* 标签是独立的一层筛选：跟当前范围（分类 / 收藏 / 自定义）叠加，
       搜索时也照常生效。点标签不再等同于搜索——搜索是全局的，
       用搜索词顶掉范围，点了标签就等于把分类范围丢了。 */
    if (state.tag) {
      list = list.filter(function (p) { return pTags(p).indexOf(state.tag) >= 0; });
    }

    if (terms.length) {
      /* 搜索一律按相关度排：「按复制次数」是浏览全库时的排序，
         若拿它盖住相关度，搜「周报」最像的那条会被按复制次数（多半都是 0）
         排到后面去，等于白搜。 */
      list = list.map(function (p, i) { return { p: p, i: i, score: relevance(p, terms) }; })
        .sort(function (a, b) { return b.score - a.score || a.i - b.i; })
        .map(function (x) { return x.p; });
    } else if (state.usedSort) {
      /* 按复制次数排列：先比次数，次数相同保持库内原有顺序（sort 在现代引擎里是稳定的） */
      list.sort(function (a, b) { return (Number(state.used[b.id]) || 0) - (Number(state.used[a.id]) || 0); });
    } else if (state.cat === 'all') {
      list = browseSorted(list);
    }
    return list;
  }

  /* 「全部提示词」页的随机顺序：按 id 与种子算一个散列值来排。
     种子在一次浏览里固定，所以翻页、收藏、展开时卡片不会跳来跳去；
     点「换一批」换种子，就换一副顺序。 */
  function browseSeedOf(id, seed) {
    var h = seed >>> 0;
    for (var i = 0; i < id.length; i++) {
      h = (Math.imul(h, 31) + id.charCodeAt(i)) >>> 0;
    }
    return h >>> 0;
  }

  function browseSorted(list) {
    var seed = browseSeed;
    return list.map(function (p, i) { return { p: p, i: i, k: browseSeedOf(p.id, seed) }; })
      .sort(function (a, b) { return a.k - b.k || a.i - b.i; })
      .map(function (x) { return x.p; });
  }

  function contextName() {
    if (state.q.trim()) return biPlain('搜索结果', tIn('en', '搜索结果'));
    if (state.cat === 'fav') return biPlain('我的收藏', tIn('en', '我的收藏'));
    if (state.cat === 'custom') return biPlain('自定义提示词', tIn('en', '自定义提示词'));
    if (state.cat === 'all') return biPlain('全部提示词', tIn('en', '全部提示词'));
    var c = getCategory(state.cat);
    return c ? biPlain(c.name || '', catTextEn(c, 'name')) : biPlain('全部提示词', tIn('en', '全部提示词'));
  }

  /* 当前生效的筛选条件：把「搜了什么 / 在哪个分类」直接摆在结果上方，
     滚远之后也能一眼看清当前范围，并且可以逐条撤掉。 */
  /* 空状态跟随当前范围给出不同说法，避免一律显示「没有找到相关提示词」。
     搜索是全局的：搜不到只与关键词有关，与进入页面时的分类无关。 */
  function renderEmptyState(count) {
    if (count) return;
    var title = $('#empty-title'), desc = $('#empty-desc'), reset = $('#empty-reset');
    var mark = $('#empty .empty-mark use');
    if (mark) mark.setAttribute('href', state.cat === 'fav' ? '#i-star' : (state.cat === 'custom' ? '#i-edit' : '#i-search'));
    if (queryTerms().length) {
      title.innerHTML = tb('没有找到相关提示词');
      desc.innerHTML = tb('在全部提示词里没搜到相关内容，换个关键词试试。');
      reset.innerHTML = tb('清空搜索与筛选');
    } else if (state.tag) {
      title.innerHTML = tb('这个标签下没有提示词');
      desc.innerHTML = tb('当前范围里没有带这个标签的条目，换个标签或换个范围看看。');
      reset.innerHTML = tb('清空标签筛选');
    } else if (state.cat === 'fav') {
      title.innerHTML = tb('还没有收藏任何提示词');
      desc.innerHTML = tb('在卡片右上角点星标即可收藏；收藏只保存在当前浏览器。');
      reset.innerHTML = tb('去看全部提示词');
    } else if (state.cat === 'custom') {
      title.innerHTML = tb('还没有自定义提示词');
      desc.innerHTML = tb('点右上角「新建」写下一条自己的提示词，保存后只留在当前浏览器。');
      reset.innerHTML = tb('去看全部提示词');
    } else if (state.cat === 'all') {
      /* 全部提示词有内容，正常情况下不会落到这里；仅防兜底误报 */
      title.innerHTML = tb('没有找到相关提示词');
      desc.innerHTML = tb('换个关键词，或清空分类与搜索条件后再试试。');
      reset.innerHTML = tb('清空搜索与筛选');
    } else {
      title.innerHTML = tb('这个分类暂时是空的');
      desc.innerHTML = tb('换个分类看看，或者新建一条属于自己的提示词。');
      reset.innerHTML = tb('查看全部提示词');
    }
  }

  /* 顶部筛选条：范围是一组单选（全部 / 收藏 / 自定义 / 当前分类），
     关键词与标签是可以逐条撤掉的条件。
     这一条不再只摆「当前生效的那一颗」——只剩一颗 chip 时，
     点它等于把整条筛选清掉，想换别的筛选只能退回别处再点。 */
  function renderFilterBar() {
    var html = '<span class="filter-label" aria-hidden="true"><svg><use href="#i-filter"></use></svg>' + tb('当前筛选') + '</span>';
    html += '<span class="filter-group" role="group" aria-label="' + esc(ta('切换范围')) + '">';
    var scopes = [
      { id: 'all', name: biKey('全部提示词'), on: state.cat === 'all' },
      { id: 'fav', name: biKey('我的收藏'), on: state.cat === 'fav' },
      { id: 'custom', name: biKey('自定义'), on: state.cat === 'custom' }
    ];
    /* 当前所在的分类也摆进这一组，标成选中：范围始终是一组单选，
       站在哪个分类一眼看得见，也能从这里直接换走。 */
    var cur = getCategory(state.cat);
    if (cur) scopes.push({ id: cur.id, name: biValue(cur.name || '', catTextEn(cur, 'name')), on: true });
    scopes.forEach(function (s) {
      html += '<button type="button" class="filter-chip filter-scope' + (s.on ? ' is-on' : '') +
        '" data-scope="' + esc(s.id) + '" aria-pressed="' + (s.on ? 'true' : 'false') + '">' +
        s.name + '</button>';
    });
    html += '</span>';
    var conds = [];
    var q = state.q.trim();
    if (q) conds.push({ key: 'q', label: biPlain('关键词', tIn('en', '关键词')), value: q });
    if (state.tag) conds.push({ key: 'tag', label: biPlain('标签', tIn('en', '标签')), value: state.tag });
    conds.forEach(function (chip) {
      html += '<button type="button" class="filter-chip" data-clear="' + chip.key + '" title="' + esc(ta('移除此条件')) + '">' +
        '<span class="fk">' + esc(chip.label) + '</span><span class="fv">' + esc(chip.value) + '</span>' +
        '<svg class="fx" aria-hidden="true"><use href="#i-close"></use></svg>' +
        '<span class="sr-only">' + tb('移除') + '</span></button>';
    });
    elFilterBar.hidden = false;
    elFilterBar.innerHTML = html;
  }

  /* 换范围：点一下就切走，不用先撤掉别的条件。
     搜索是全局的（有搜索词时分类范围不参与），所以换范围顺手清掉搜索词，
     否则点了看着像没反应。 */
  function switchScope(id) {
    if (id === state.cat) return;
    chooseCategory(id);
  }

  function clearFilter(key) {
    if (key === 'q') {
      clearTimeout(searchTimer);
      state.prevCat = '';   /* 全局清空：范围回到「全部提示词」，不还旧档 */
      setSearch('', true);
    } else if (key === 'tag') {
      state.tag = '';
      resetView();
      render();
    }
  }

  function render(keepFocus) {
    var list = filtered();
    var terms = queryTerms();
    /* 重绘会整片换掉网格里的卡片节点，键盘用户刚选中的那张连同焦点一起没了：
       自动接续每扩一页就重画一次，方向键随即失灵（下次按键又从第一张开始）。
       所以重绘前先记住选中的卡片 id，画完再把它找回来。 */
    var keepId = keepFocus ? state.focusId : null;
    /* 「全部提示词」页：上面是全库目录，下面是随机顺序的卡片流。
       其余页面（分类、收藏、自定义、搜索）按库内顺序列，顺序本身有意义。
       随机序已在 filtered() 里排好，这里直接切前 N 条。 */
    var browse = state.cat === 'all' && !terms.length;
    var shown = list.slice(0, state.limit);
    elContext.textContent = contextName();

    /* 分类页先给一句「这一类管什么」：分类的 desc 原本只挂在侧栏与目录的
       悬停提示里，进分类页反而看不到，进来的人不知道该在这里找什么。 */
    var lead = '';
    if (!browse && !terms.length) {
      var cat = getCategory(state.cat);
      if (cat && !cat.internal && cat.desc) {
        lead = '<p class="cat-lead"><span class="cat-lead-label">' + tb('这一类覆盖') + '</span>' +
          biValue(cat.desc, catTextEn(cat, 'desc')) + '</p>';
      }
    }

    /* 目录每页都摆全份：选中什么分类，其余分类照旧显示，
       想换去哪个直接点，不必退回「全部提示词」再点一次。
       目录与分类说明放在结果外面：没有结果时也留着，
       空状态不会把可选的分类一并带走。 */
    elGrid.innerHTML = lead + allMapHTML() +
      '<div class="grid-body"' + (list.length ? '' : ' hidden') + '>' +
      (browse ? randomBarHTML() : '') + gridHTML(shown, terms) + '</div>';
    var shownCount = shown.length;
    elStat.innerHTML = tb(terms.length ? '找到 {n} 条' : '共 {n} 条', { n: { html: '<b>' + list.length + '</b>' } }) +
      (shownCount < list.length ? tb(' · 已显示 {n}', { n: shownCount }) : '');

    elEmpty.hidden = list.length > 0;
    elGrid.hidden = false;   /* 外壳留着：目录与分类说明不因没结果而消失 */
    renderFilterBar();
    renderEmptyState(list.length);
    updateExportNote();
    mountSentinel(list);

    var usedSortBtn = $('#btn-used-sort');
    usedSortBtn.classList.toggle('is-on', state.usedSort);
    usedSortBtn.setAttribute('aria-pressed', state.usedSort ? 'true' : 'false');
    /* 提示文字跟着状态走：开着时说明「再点一次关掉」，别让人猜这是个不可逆的开关。
       有搜索词时结果按相关度排，这个开关不参与——写明它管的是无搜索词时的顺序，
       否则会以为开关坏了。 */
    var usedSortLabel;
    /* 无障碍名必须包含按钮上看得见的文字（WCAG 2.5.3「标签含名称」）：
       读屏念出的名字里若没有「按复制次数排列」，语音控制用户按字面说
       「按复制次数排列」就找不到这个按钮。所以解释一律接在可见文字后面。 */
    if (terms.length) {
      usedSortLabel = biPlain(
        tIn('zh', '按复制次数排列：搜索时按相关度排序，此开关在无搜索词时生效') +
          (state.usedSort ? tIn('zh', '（当前已开启）') : ''),
        tIn('en', '按复制次数排列：搜索时按相关度排序，此开关在无搜索词时生效') +
          (state.usedSort ? tIn('en', '（当前已开启）') : ''));
    } else {
      var tailKey = state.cat === 'all' ? '随机顺序' : '原有顺序';
      usedSortLabel = state.usedSort
        ? biPlain(tIn('zh', '按复制次数排列：关闭后恢复') + tIn('zh', tailKey),
          tIn('en', '按复制次数排列：关闭后恢复') + tIn('en', tailKey))
        : biPlain(tIn('zh', '按复制次数排列：把当前列表按复制次数从多到少排列'),
          tIn('en', '按复制次数排列：把当前列表按复制次数从多到少排列'));
    }
    usedSortBtn.title = usedSortLabel;
    usedSortBtn.setAttribute('aria-label', usedSortLabel);

    var remaining = Math.max(0, list.length - shownCount);
    elLoadMore.hidden = remaining === 0;
    if (remaining) {
      $('#btn-load-more').innerHTML = '<span>' + tb('再显示 {n} 条', { n: Math.min(PAGE_SIZE, remaining) }) + '</span>' + icon('chevron');
      $('#load-more-count').innerHTML = tb('还有 {n} 条未显示', { n: remaining });
    }
    /* 重绘后卡片都是新节点，原先持有焦点的元素已被销毁，选中态随之清空 */
    state.focusIndex = -1;
    if (keepId) restoreFocus(keepId);
    syncNav();
  }

  /* 重绘后把焦点还给原来那张卡：自动接续会重建整片网格，
     键盘用户不该因此被甩回列表开头。找不到（条目被换掉了）就不动。 */
  function restoreFocus(id) {
    var cards = $$('.card', elGrid);
    for (var i = 0; i < cards.length; i++) {
      if (cards[i].dataset.id === id) {
        setKbdCard(cards[i]);
        cards[i].focus({ preventScroll: true });
        return;
      }
    }
  }

  function gridHTML(items, terms) {
    if (!items.length) return '';
    return '<div class="grid">' + items.map(function (p) { return cardHTML(p, terms); }).join('') + '</div>';
  }

  /* 目录用：按分区把分类排好（含用户自建分类），只取分类，不做条目分组。
     分类页与「全部提示词」页首目录共用这一份清单。 */
  function sectionCats() {
    var byId = {};
    categories.forEach(function (c) { byId[c.id] = c; });
    var groups = [];
    (DATA.sections || []).forEach(function (sec) {
      var cats = (sec.categories || []).map(function (cid) { return byId[cid]; })
        .filter(function (c) { return c && !c.internal; });
      if (cats.length) groups.push({ name: sec.name, cats: cats });
    });
    var taken = {};
    groups.forEach(function (g) { g.cats.forEach(function (c) { taken[c.id] = true; }); });
    /* 用户自建分类不在内部分区里，单独一行并排在库内分区前 */
    var extra = categories.filter(function (c) {
      return !c.internal && !taken[c.id] && c.prompts.length;
    });
    if (extra.length) groups.unshift({ name: '我的分类', cats: extra });
    return groups;
  }

  /* 分类目录：所有分区与分类一览，点分类直达对应页。
     哪一页都摆同一份完整的：选中一个分类后，其余分类照旧显示，
     当前的标成选中——想换去哪个直接点，不必退回重来。 */
  function allMapHTML() {
    var html = '<nav class="all-map" aria-label="' + esc(ta('全部分类目录')) + '">';
    sectionCats().forEach(function (g) {
      var chips = g.cats.map(function (c) {
        var on = c.id === state.cat;
        var desc = biPlain(c.desc || '', catTextEn(c, 'desc'));
        return '<button type="button" class="map-chip' + (on ? ' is-on' : '') + '" data-cat="' + esc(c.id) + '"' +
          (on ? ' aria-current="page"' : '') +
          (desc ? ' title="' + esc(desc) + '"' : '') + '>' +
          biValue(c.name || '', catTextEn(c, 'name')) + '<span class="cc">' + c.prompts.length + '</span></button>';
      }).join('');
      html += '<div class="all-map-row" data-section="' + esc(g.name) + '">' +
        '<span class="all-map-sec">' + biValue(g.name, sectionTextEn(g.name)) + '</span>' +
        '<div class="all-map-chips">' + chips + '</div></div>';
    });
    return html + '</nav>';
  }

  /* 目录下面接一句说明加一个「换一批」：这批卡片按随机顺序给，
     看腻了可以重换一副，不影响上面目录的定位。
     开了「按复制次数排列」时顺序由复制次数定，这行就只作说明——
     要写明是「全部条目」按次数排，否则会被当成只重排眼前这批随机卡片。 */
  function randomBarHTML() {
    var note = state.usedSort
      ? tb('全部提示词按复制次数从多到少排列')
      : tb('下面是随机顺序的提示词');
    var btn = state.usedSort ? '' :
      '<button type="button" class="text-btn" data-act="reshuffle">' + tb('换一批') + '</button>';
    return '<div class="all-random"><span class="all-random-note">' + note + '</span>' + btn + '</div>';
  }

  function hasShort(p) {
    var short = pText(p, 'short'), content = pText(p, 'content');
    return !!(short && short.trim() && short.trim() !== content.trim());
  }

  function cardHTML(p, terms) {
    var used = state.used[p.id] || 0;
    /* 双语档里中英标签一一对应：中文在前，英文在后 */
    var zhTags = p.tags || [];
    var enTags = pTagsEn(p);
    var tagList = state.lang === 'en' ? (enTags.length ? enTags : zhTags) : zhTags;
    var tags = tagList.map(function (tag, i) {
      /* 标签是一层筛选：单选，点一个就按这个标签收窄，
         再点同一个取消，点别的直接换过去。 */
      var on = state.tag === tag;
      var tagTitle = state.lang === 'en' ? 'Filter by tag: ' + tag
        : biPlain('按标签筛选：' + tag, 'Filter by tag: ' + (enTags[i] || tag));
      return '<button type="button" class="tag' + (on ? ' is-on' : '') + '" data-tag="' + esc(tag) + '"' +
        ' aria-pressed="' + (on ? 'true' : 'false') + '" title="' + esc(tagTitle) + '">' +
        biHl(tag, enTags[i] || '', terms) + '</button>';
    }).join('');
    var safeId = esc(p.id);
    var fav = !!state.fav[p.id];
    var variants = hasShort(p) ?
      '<section class="variant variant-short"><div class="variant-head">' +
      '<span class="variant-label">' + tb('简洁表达') + '</span>' +
      '<div class="variant-actions"><button class="copy-btn" type="button" data-act="copy-short" aria-label="' + esc(ta('复制简洁表达')) + '">' + icon('copy') + '<span>' + tb('复制') + '</span></button></div></div>' +
      '<div class="variant-body">' + biHl(pText(p, 'short'), pTextEn(p, 'short'), terms, true) + '</div></section>' +
      '<section class="variant variant-full"><div class="variant-head">' +
      '<span class="variant-label">' + tb('详细表达') + '</span>' +
      '<div class="variant-actions"><button class="copy-btn" type="button" data-act="copy" aria-label="' + esc(ta('复制详细表达')) + '">' + icon('copy') + '<span>' + tb('复制') + '</span></button></div></div>' +
      '<div class="variant-body">' + biHl(pText(p, 'content'), pTextEn(p, 'content'), terms, true) + '</div></section>' :
      '<section class="variant variant-single"><div class="variant-head">' +
      '<span class="variant-label">' + tb('提示词正文') + '</span>' +
      '<div class="variant-actions"><button class="copy-btn" type="button" data-act="copy" aria-label="' + esc(ta('复制提示词')) + '">' + icon('copy') + '<span>' + tb('复制') + '</span></button></div></div>' +
      '<div class="variant-body">' + biHl(pText(p, 'content'), pTextEn(p, 'content'), terms, true) + '</div></section>';

    return '<article class="card" data-id="' + safeId + '" tabindex="-1" aria-labelledby="title-' + safeId + '">' +
      '<div class="card-top"><span class="card-category"><span class="category-name">' + biValue(p.catName, p.catNameEn) + '</span></span><div class="card-tools">' +
      '<button class="card-tool" type="button" data-act="share" title="' + esc(ta('复制这条提示词的链接')) + '" aria-label="' + esc(ta('复制链接')) + '">' + icon('link') + '</button>' +
      '<button class="card-tool fav-btn' + (fav ? ' is-on' : '') + '" type="button" data-act="fav" title="' + esc(ta(fav ? '取消收藏' : '收藏')) + '" aria-label="' + esc(ta(fav ? '取消收藏' : '收藏')) + '" aria-pressed="' + fav + '">' + icon('star') + '</button>' +
      '</div></div>' +
      '<h3 class="card-title" id="title-' + safeId + '">' + biHl(pText(p, 'title'), pTextEn(p, 'title'), terms) + '</h3>' +
      (tags ? '<div class="tags">' + tags + '</div>' : '') +
      cardNoteHtml(p, terms) +
      variants +
      '<div class="card-foot' + (p.custom || used ? '' : ' is-empty') + '">' +
      (p.custom ? '<button class="copy-btn edit-btn" type="button" data-act="edit">' + icon('edit') + tb('编辑') + '</button>' +
        '<button class="copy-btn delete-btn" type="button" data-act="del">' + icon('trash') + tb('删除') + '</button>' : '') +
      '<span class="used">' + (used ? copiedCountText(used) : '') + '</span></div></article>';
  }

  function resetView() {
    state.focusIndex = -1;
    state.limit = PAGE_SIZE;
  }

  /* ---------- 滚动自动接续 ---------- */
  /* 网格末尾埋一个隐形哨兵，滚到附近就扩一页——插入点在视口边缘之外，
     上方内容不动，滚动位置不被顶走。「再显示」按钮保留，作为键盘用户与
     IntersectionObserver 不可用时的手动兜底。 */
  var sentinelTick = 0;   /* 回调节流与重入保护：一次触发处理完前不再响应 */
  var scrollObserver = null;
  /* 跳转锁：平滑滚动途中不能触发自动展开——
     哨兵一命中就重绘，目标节点会被销毁，滚动会停在过期坐标上。
     锁到滚动结束（连续一小段时间没有滚动事件）再放开。 */
  var jumpLock = false;
  var jumpUnlockTimer = 0;

  function lockJump() {
    jumpLock = true;
    clearTimeout(jumpUnlockTimer);
    /* 兜底：滚动事件没来（比如目标已在视口内）也要放开，否则自动展开会停摆 */
    jumpUnlockTimer = setTimeout(function () { jumpLock = false; }, 1200);
  }

  function unlockJumpOnIdle() {
    if (!jumpLock) return;
    clearTimeout(jumpUnlockTimer);
    jumpUnlockTimer = setTimeout(function () { jumpLock = false; }, 160);
  }

  function getScrollObserver() {
    if (scrollObserver || !('IntersectionObserver' in window)) return scrollObserver;
    scrollObserver = new IntersectionObserver(function (entries) {
      if (!entries.some(function (e) { return e.isIntersecting; })) return;
      if (jumpLock) return;
      if (sentinelTick) return;
      sentinelTick = setTimeout(function () {
        sentinelTick = 0;
        var hit = entries.filter(function (e) {
          return e.isIntersecting && e.target.isConnected && !e.target.hidden;
        })[0];
        if (!hit) return;
        state.limit += PAGE_SIZE;
        render(true);   /* 追加内容，保留键盘用户正在看的那张卡 */
      }, 90);
      /* rootMargin 只向下扩：视口上方的哨兵不触发，往回滚时不会在头顶插入内容 */
    }, { rootMargin: '0px 0px 600px 0px' });
    return scrollObserver;
  }

  /* 哨兵节点随 innerHTML 重绘一起被销毁，render 末尾统一重新挂载与观测 */
  var sentinelNodes = [];   /* 已观测的哨兵节点：重绘后旧节点已从 DOM 移除，
                              必须解除观测，否则观察器会一直攒着这些死节点 */
  function mountSentinel(list) {
    var observer = getScrollObserver();
    if (!observer) return;
    sentinelNodes.forEach(function (n) { observer.unobserve(n); });
    sentinelNodes = [];
    if (list.length > state.limit) {
      var node = document.createElement('div');
      node.className = 'load-sentinel';
      node.setAttribute('aria-hidden', 'true');
      elGrid.appendChild(node);
      sentinelNodes.push(node);
    }
    $$('.load-sentinel', elGrid).forEach(function (n) { observer.observe(n); });
  }

  function setSearch(value, global) {
    clearTimeout(searchTimer);
    state.q = value;
    elSearch.value = value;
    elSearchClear.hidden = !value;
    if (elSearchKbd) elSearchKbd.hidden = !!value;   /* 有内容时让位给清空按钮，两者重叠 */
    /* 搜索默认全局：设了搜索词就退出分类范围（global 参数保留给「手动清空」路径，
       清空时不强切页面，停留在当前分类）。 */
    if (global || value.trim()) state.cat = 'all';
    resetView();
    render();
    ensureContentVisible();
  }

  function preferredScrollBehavior() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  }

  function scrollToContent() {
    var headerOffset = $('.topbar').offsetHeight + 20;
    var top = $('#main').getBoundingClientRect().top + window.scrollY - headerOffset;
    window.scrollTo({ top: Math.max(0, top), behavior: preferredScrollBehavior() });
  }

  /* 「换一批」后回到随机条那一行：重排过的卡片要从头看起，
     不然视口停在原处，看着像什么都没换。 */
  function scrollToRandomBar() {
    var bar = $('.all-random');
    if (!bar) { scrollToContent(); return; }
    var headerOffset = $('.topbar').offsetHeight + 20;
    var top = bar.getBoundingClientRect().top + window.scrollY - headerOffset;
    window.scrollTo({ top: Math.max(0, top), behavior: preferredScrollBehavior() });
  }

  /* 内容整体被替换（搜索/清空/排序切换）后调用：视口若还停在旧内容的深处，
     用户看到的只是新结果的中段——拉回内容区顶部，从第一条开始看。
     视口在顶附近（正在打字补关键词）时不动作，不与用户抢滚动。 */
  function ensureContentVisible() {
    var mainTop = $('#main').getBoundingClientRect().top + window.scrollY;
    if (window.scrollY > mainTop + 120) scrollToContent();
  }

  /* 标签筛选：单选一层。点一个标签把结果收窄到这个标签，再点同一个取消；
     点别的标签直接换过去。范围（分类 / 收藏 / 自定义）不受影响——
     标签是叠在范围上的一层，不拿它顶掉范围。 */
  function toggleTag(name) {
    state.tag = state.tag === name ? '' : name;
    resetView();
    render(true);
    ensureContentVisible();
  }

  function chooseCategory(id) {
    var drawerOpen = elSidebar.classList.contains('is-open');
    /* 点分类=离开搜索模式：搜索是全局的，不随分类收窄，
       留着搜索词会让框里的话与看到的结果对不上，所以一并清掉。 */
    if (state.q) {
      clearTimeout(searchTimer);
      state.q = '';
      elSearch.value = '';
      elSearchClear.hidden = true;
      if (elSearchKbd) elSearchKbd.hidden = false;
    }
    state.cat = id;
    /* 点分类就是换范围：搜索前那一档的记号在这里作废。
       否则「A 分类→搜索→点 B 分类→再搜索→清空」会还回 A 而不是 B
       （搜索只在 prevCat 为空时才记新值，旧的还挂着就不会被覆盖）。 */
    state.prevCat = '';
    resetView();
    closeSidebar(false);
    render();
    if (drawerOpen) elContext.focus({ preventScroll: true });
    scrollToContent();
  }

  /* ---------- 复制与分享 ---------- */
  function activePrefix() {
    if (state.opts.prefix === '__custom') return state.opts.customPrefix.trim();
    return state.opts.prefix;
  }

  /* 追加段 = 选中的指令块（若有）+ 自定义指令（若有），各占一段 */
  function activeBlocks() {
    var parts = [];
    var b = blockList.filter(function (x) { return x.id === state.opts.block; })[0];
    if (b) parts.push(bilingualBody(pText(b, 'content'), pTextEn(b, 'content')));
    return parts;
  }

  function activeCustomBlock() {
    /* 自定义文本始终是附加段：选库存块时叠加在块后面，选「自定义…」时它就是唯一附加段 */
    return state.opts.customBlock.trim();
  }

  /* 复制次数的说法：英文里 1 次是单数（Copied once），其余用复数，
     一律写成 "Copied 1 times" 不通。 */
  function copiedCountText(n) {
    return n === 1 ? tb('已复制 1 次') : tb('已复制 {n} 次', { n: n });
  }

  /* 一段正文在复制时的样子：双语档里中英两版都带上，中文在前、英文在后，
     中间空一行分开。英文缺译文时只带中文，不留空段。 */
  function bilingualBody(zh, en) {
    if (!isBoth()) return zh;
    if (!en || en === zh) return zh;
    return zh + '\n\n' + en;
  }

  function buildText(p, variant) {
    var body = variant === 'short' && hasShort(p) ? pText(p, 'short') : pText(p, 'content');
    var en = variant === 'short' && hasShort(p) ? pTextEn(p, 'short') : pTextEn(p, 'content');
    body = bilingualBody(body, en);
    var blocks = activeBlocks();
    var custom = activeCustomBlock();
    if (custom) blocks.push(custom);
    if (blocks.length) body += '\n\n' + blocks.join('\n\n');
    var prefix = activePrefix();
    return prefix ? prefix + ' ' + body : body;
  }

  function doCopy(p, card, variant) {
    copyText(buildText(p, variant)).then(function () {
      state.used[p.id] = (Number(state.used[p.id]) || 0) + 1;
      store.set(LS.used, state.used);
      var copiedLabel = hasShort(p) ? (variant === 'short' ? '简洁表达' : '详细表达') : '提示词';
      toast(tb('已复制' + copiedLabel));
      var btn = card && card.querySelector(variant === 'short' ? '[data-act="copy-short"]' : '[data-act="copy"]');
      if (btn) {
        clearTimeout(btn._copyTimer);
        btn.innerHTML = icon('check') + '<span>' + tb('已复制') + '</span>';
        btn.classList.add('is-done');
        btn._copyTimer = setTimeout(function () {
          btn.innerHTML = icon('copy') + '<span>' + tb('复制') + '</span>';
          btn.classList.remove('is-done');
        }, 1500);
      }
      var used = card && card.querySelector('.used');
      if (used) {
        used.innerHTML = copiedCountText(state.used[p.id]);
        used.parentElement.classList.remove('is-empty');
      }
    }, function () { toast(tb('复制失败，请手动选中文本复制')); });
  }

  function legacyCopy(text) {
    return new Promise(function (resolve, reject) {
      var active = document.activeElement;
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      if (active && active.isConnected && active.focus) {
        try { active.focus({ preventScroll: true }); } catch (e) { active.focus(); }
      }
      if (ok) resolve(); else reject(new Error('copy failed'));
    });
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () { return legacyCopy(text); });
    }
    return legacyCopy(text);
  }

  function sharePrompt(p) {
    var url = location.href.split('#')[0] + '#' + encodeURIComponent(p.id);
    copyText(url).then(function () { toast(tb('链接已复制，可直达这条提示词')); }, function () { toast(tb('链接复制失败')); });
  }

  /* ---------- 导出为文件 ---------- */
  function downloadFile(filename, text, mime) {
    var blob = new Blob([text], { type: mime + ';charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function exportStamp() {
    var d = new Date();
    var p = function (n) { return (n < 10 ? '0' : '') + n; };
    return '' + d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate());
  }

  /* 导出的是原始正文：不套用复制设置里的任务命令与指令块，
     这样存下来的文件是可以直接复用/再编辑的提示词本身。 */
  /* 未分类的自定义条目在卡片上显示「自定义」，但原始归属是「我的自定义」。
     导出必须写原始归属，否则从收藏文件恢复时会被建成一个新的自建分类。 */
  function exportCategory(p) {
    return p.custom && typeof p.category === 'string' && p.category.trim() ? p.category : p.catName;
  }

  function promptsToMarkdown(list) {
    var out = ['# ' + t('GUAN 提示词库导出'), '',
      '- ' + t('来源') + (state.lang === 'en' ? ': ' : '：') + 'https://prompt.guanjihuan.com',
      '- ' + t('导出时间') + (state.lang === 'en' ? ': ' : '：') + new Date().toLocaleString(state.lang === 'en' ? 'en-US' : 'zh-CN'),
      '- ' + t('条目数') + (state.lang === 'en' ? ': ' : '：') + list.length, ''];
    list.forEach(function (p) {
      out.push('## ' + pText(p, 'title').replace(/[\r\n]+/g, ' '));
      out.push('');
      out.push('- ' + t('分类') + (state.lang === 'en' ? ': ' : '：') + exportCategory(p));
      if (pTags(p).length) out.push('- ' + t('标签') + (state.lang === 'en' ? ': ' : '：') + pTags(p).join(state.lang === 'en' ? ', ' : '、'));
      if (p.id) out.push('- id' + (state.lang === 'en' ? ': ' : '：') + p.id);
      if (p.note) out.push('- ' + t('备注') + (state.lang === 'en' ? ': ' : '：') + p.note);
      out.push('');
      out.push(mdEscapeBody(pText(p, 'content')));
      if (hasShort(p)) {
        out.push('');
        /* 简洁表达允许换行；每一行都写成引用行，导入时才能与正文分清。
           单行条目的导出格式保持不变。 */
        out.push('> ' + t('简洁表达') + (state.lang === 'en' ? ': ' : '：') + mdEscapeBody(pText(p, 'short')).replace(/\r\n?|\n/g, '\n> '));
      }
      out.push('');
      out.push('---');
      out.push('');
    });
    return out.join('\n');
  }

  function promptsToJSON(list) {
    return JSON.stringify({
      version: 1,
      exported_at: new Date().toISOString(),
      source: 'https://prompt.guanjihuan.com',
      count: list.length,
      prompts: list.map(function (p) {
        return {
          id: p.id,
          title: pText(p, 'title'),
          category: exportCategory(p),
          tags: pTags(p),
          content: pText(p, 'content'),
          short: hasShort(p) ? pText(p, 'short') : '',
          note: p.note || ''
        };
      })
    }, null, 2);
  }

  /* 导出只覆盖两类内容：我的收藏、我的自定义。 */
  function exportFav(format) {
    var list = allPrompts().filter(function (p) { return state.fav[p.id]; });
    if (!list.length) { toast(tb('还没有收藏任何提示词')); return; }
    var name = 'prompt-library-fav-' + exportStamp();
    if (format === 'json') {
      downloadFile(name + '.json', promptsToJSON(list), 'application/json');
    } else {
      downloadFile(name + '.md', promptsToMarkdown(list), 'text/markdown');
    }
    toast(tb('已导出 {n} 条收藏', { n: list.length }));
  }

  function updateExportNote() {
    var favCount = allPrompts().filter(function (p) { return state.fav[p.id]; }).length;
    var customCount = state.custom.length;
    var note = $('#export-note');
    if (note) {
      note.innerHTML = tb('我的收藏 {fav} 条、自定义 {custom} 条；导出的是原始正文，不含复制设置里的任务命令与指令块。', {
        fav: favCount, custom: customCount
      });
    }
  }

  function selectedBlockTitle() {
    if (state.opts.block === '__custom') return '';
    var b = blockList.filter(function (x) { return x.id === state.opts.block; })[0];
    return b ? pText(b, 'title').replace(/指令块$/, '').replace(/\s+Instruction Block$/i, '') : '';
  }

  /* 指令块标题的中英两版：英文版去掉结尾的 Instruction Block。 */
  function selectedBlockTitleEn() {
    if (state.opts.block === '__custom') return '';
    var b = blockList.filter(function (x) { return x.id === state.opts.block; })[0];
    return b ? pTextEn(b, 'title').replace(/\s+Instruction Block$/i, '') : '';
  }

  /* 复制设置摘要：中文一版、英文一版，各自成句，双语档里并排列出。 */
  function optionSummary() {
    var prefix = activePrefix();
    var title = selectedBlockTitle();
    var titleEn = selectedBlockTitleEn();
    function parts(lang) {
      var list = [];
      if (prefix) {
        var cmd = tIn(lang, state.opts.prefix === '__custom' ? '自定义任务命令' : '任务命令');
        list.push(state.opts.prefix === '__custom' ? cmd + ' ' + prefix : prefix + ' ' + cmd);
      }
      if (title) list.push(tIn(lang, '指令块「{title}」', { title: lang === 'en' ? (titleEn || title) : title }));
      if (activeCustomBlock()) list.push(tIn(lang, '自定义指令'));
      return list;
    }
    var zh = parts('zh'), en = parts('en');
    if (!zh.length) {
      return biValue(tIn('zh', '当前为原始复制，不加命令或指令块。'), tIn('en', '当前为原始复制，不加命令或指令块。'));
    }
    return biValue(
      tIn('zh', '复制时将添加：{items}。', { items: zh.join(tIn('zh', '、')) }),
      tIn('en', '复制时将添加：{items}。', { items: en.join(tIn('en', '、')) }));
  }

  function updateOptionSummary() {
    var command = elPrefix.options[elPrefix.selectedIndex];
    var customPrefix = state.opts.prefix === '__custom';
    var prefix = activePrefix();
    $('#command-preview').hidden = !prefix;
    /* 命令说明：data-desc 存中文原文，英文从界面字典取 */
    var descZh = customPrefix
      ? (prefix ? tIn('zh', '将使用自定义任务命令：') + prefix : '')
      : (command && prefix ? (command.dataset.desc || '') : '');
    var descEn = customPrefix
      ? (prefix ? tIn('en', '将使用自定义任务命令：') + prefix : '')
      : (command && prefix ? tIn('en', command.dataset.desc || '') : '');
    $('#command-description').innerHTML = biValue(descZh, descEn);
    var blocks = activeBlocks();
    var custom = activeCustomBlock();
    $('#block-preview').hidden = !(blocks.length || custom);
    $('#block-preview-content').textContent = blocks.concat(custom ? [custom] : []).join('\n\n');
    $('#copy-mode').innerHTML = optionSummary();
    $('#copy-options-dot').hidden = !(prefix || blocks.length || custom);
  }

  function saveOptions() {
    state.opts.prefix = elPrefix.value;
    state.opts.block = elBlock.value;
    /* 存原文、使用时才 trim：回写 trim 值会吃掉正在输入的结尾空格 */
    if (state.opts.prefix === '__custom') state.opts.customPrefix = elPrefixCustom.value;
    state.opts.customBlock = elBlockCustom.value;
    store.set(LS.opts, state.opts);
    updateOptionSummary();
  }

  function syncCustomInputs() {
    elPrefixCustom.hidden = state.opts.prefix !== '__custom';
    elBlockCustom.hidden = state.opts.block !== '__custom';
    if (state.opts.prefix === '__custom' && !elPrefixCustom.value) elPrefixCustom.value = state.opts.customPrefix;
    if (state.opts.block === '__custom' && !elBlockCustom.value) elBlockCustom.value = state.opts.customBlock;
  }

  function renderBlockOptions() {
    elBlock.innerHTML = '';
    var empty = document.createElement('option');
    empty.value = '';
    empty.textContent = biPlain('不附加', tIn('en', '不附加'));
    elBlock.appendChild(empty);
    blockList.forEach(function (b) {
      var option = document.createElement('option');
      option.value = b.id;
      option.textContent = biPlain(pText(b, 'title'), pTextEn(b, 'title'));
      elBlock.appendChild(option);
    });
    var custom = document.createElement('option');
    custom.value = '__custom';
    custom.textContent = biPlain('自定义…', tIn('en', '自定义…'));
    elBlock.appendChild(custom);
    elBlock.value = state.opts.block === '__custom' || blockList.some(function (b) { return b.id === state.opts.block; })
      ? state.opts.block : '';
    state.opts.block = elBlock.value;
    syncCustomInputs();
  }

  /* ---------- 收藏 ---------- */
  function toggleFav(p) {
    var willFav = !state.fav[p.id];
    if (willFav) state.fav[p.id] = true;
    else delete state.fav[p.id];
    store.set(LS.fav, state.fav);
    renderNav();
    if (state.cat === 'fav') render();
    else {
      var card = $$('.card', elGrid).filter(function (c) { return c.dataset.id === p.id; })[0];
      var btn = card && card.querySelector('[data-act="fav"]');
      if (btn) {
        btn.classList.toggle('is-on', willFav);
        btn.setAttribute('aria-pressed', willFav ? 'true' : 'false');
        btn.setAttribute('aria-label', ta(willFav ? '取消收藏' : '收藏'));
        btn.title = ta(willFav ? '取消收藏' : '收藏');
      }
    }
    toast(tb(willFav ? '已加入收藏' : '已取消收藏'));
  }

  /* ---------- 自定义提示词 ---------- */
  function uniqueCustomId() {
    return 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  /* 自建分类不能借用库内分类名：同名会让 buildModel 把条目塞进官方分类，
     看起来像可编辑的官方条目。与导入路径用的是同一条规则。 */
  function safeCustomCategory(name) {
    var n = typeof name === 'string' ? name.trim().slice(0, 40) : '';
    if (!n || n === '我的自定义') return '我的自定义';
    var clash = DATA.categories.some(function (x) {
      var en = DATA.en && DATA.en.categories && DATA.en.categories[x.id];
      return x.name === n || (en && en.name === n);
    });
    return clash ? '我的自定义' : n;
  }

  /* 已有自建分类名：新建时作为候选填进 datalist */
  function customCategoryNames() {
    var names = [];
    state.custom.forEach(function (c) {
      if (!c || typeof c !== 'object') return;
      var n = typeof c.category === 'string' ? c.category.trim() : '';
      if (n && n !== '我的自定义' && names.indexOf(n) < 0) names.push(n);
    });
    return names;
  }

  function openCustom(p) {
    var editing = !!(p && p.custom);
    state.editing = editing ? p.id : null;
    $('#cm-title').value = editing ? p.title : '';
    $('#cm-body').value = editing ? p.content : '';
    $('#cm-short').value = editing ? (p.short || '') : '';
    $('#cm-note').value = editing ? (p.note || '') : '';
    $('#cm-category').value = editing ? (p.category || '') : '';
    var list = $('#cm-category-list');
    if (list) {
      list.innerHTML = customCategoryNames().map(function (n) {
        return '<option value="' + esc(n) + '"></option>';
      }).join('');
    }
    $('#modal-title').innerHTML = tb(editing ? '编辑提示词' : '新建提示词');
    $('#cm-save').innerHTML = tb(editing ? '保存修改' : '保存提示词');
    renderCustomList();
    if (elModal.hidden) openOverlay(elModal);
    setTimeout(function () { $('#cm-title').focus(); }, 30);
  }

  function saveCustom(ev) {
    if (ev) ev.preventDefault();
    var title = $('#cm-title').value.trim();
    var body = $('#cm-body').value.trim();
    if (!title || !body) { toast(tb('请填写标题和提示词正文')); return; }
    var id = state.editing || uniqueCustomId();
    var short = $('#cm-short').value.trim();
    if (short === body) short = '';
    var current = state.editing ? state.custom.filter(function (c) { return c.id === state.editing; })[0] : null;
    var item = {
      id: id,
      title: title,
      content: body,
      /* 编辑保留原标签（导入的条目可能带标签，弹窗里没有标签编辑框，不能静默清掉） */
      tags: (current && Array.isArray(current.tags)) ? current.tags : [],
      short: short,
      note: $('#cm-note').value.trim(),
      category: safeCustomCategory($('#cm-category').value)
    };
    if (state.editing) state.custom = state.custom.map(function (c) { return c.id === state.editing ? item : c; });
    else state.custom.unshift(item);
    store.set(LS.custom, state.custom);
    state.editing = null;
    /* 本次保存优先于弹窗里此前导入留下的待定位项，关闭后只定位刚保存的条目。 */
    pendingRevealId = null;
    closeOverlay(elModal);
    rebuild();
    revealPrompt(item.id);
    toast(item.category === '我的自定义' ? tb('已保存到「自定义」') : tb('已保存到「{category}」', { category: item.category }));
  }

  function removeCustom(p) {
    if (!confirm(ta('删除这条自定义提示词？此操作无法撤销。'))) return;
    state.custom = state.custom.filter(function (c) { return c.id !== p.id; });
    delete state.fav[p.id];
    delete state.used[p.id];
    store.set(LS.custom, state.custom);
    store.set(LS.fav, state.fav);
    store.set(LS.used, state.used);
    if (state.editing === p.id) state.editing = null;
    if (pendingRevealId === p.id) pendingRevealId = null;
    rebuild();
    if (!elModal.hidden) renderCustomList();
    toast(tb('已删除'));
  }

  function renderCustomList() {
    var box = $('#cm-list');
    $('#cm-count').textContent = state.custom.length;
    if (!state.custom.length) {
      box.innerHTML = '<p class="empty-note">' + tb('还没有自定义提示词，保存后会显示在这里。') + '</p>';
      return;
    }
    box.innerHTML = state.custom.map(function (c) {
      return '<div class="row"><span class="nm">' + esc(c.title) + '</span>' +
        '<button class="copy-btn" type="button" data-edit="' + esc(c.id) + '">' + tb('编辑') + '</button>' +
        '<button class="copy-btn delete" type="button" data-del="' + esc(c.id) + '">' + tb('删除') + '</button></div>';
    }).join('');
    $$('[data-edit]', box).forEach(function (b) {
      b.addEventListener('click', function () {
        var c = state.custom.filter(function (x) { return x.id === b.dataset.edit; })[0];
        if (c) openCustom(Object.assign({ custom: true }, c));
      });
    });
    $$('[data-del]', box).forEach(function (b) {
      b.addEventListener('click', function () {
        var c = state.custom.filter(function (x) { return x.id === b.dataset.del; })[0];
        if (c) removeCustom(c);
      });
    });
  }

  function exportCustom() {
    if (!state.custom.length) { toast(tb('还没有自定义提示词')); return; }
    var payload = { version: 1, exported_at: new Date().toISOString(), custom: state.custom };
    downloadFile('prompt-library-custom-' + exportStamp() + '.json', JSON.stringify(payload, null, 2), 'application/json');
    toast(tb('已导出 {n} 条自定义提示词', { n: state.custom.length }));
  }

  function exportCustomMd() {
    if (!state.custom.length) { toast(tb('还没有自定义提示词')); return; }
    var list = state.custom.map(function (c) {
      return Object.assign({}, c, { catName: c.category || '我的自定义' });
    });
    downloadFile('prompt-library-custom-' + exportStamp() + '.md', promptsToMarkdown(list), 'text/markdown');
    toast(tb('已导出 {n} 条自定义提示词', { n: list.length }));
  }

  /* ---------- 导入 ---------- */
  /* 把一条外部条目加进「自定义」。返回 'added' / 'duplicate' / 'invalid'。
     条目自带 id 且已被占用 → 'duplicate'（说明导入过或与现有条目冲突，跳过防翻倍）；
     与库内 id 冲突尤其要拦：buildModel 建索引时自定义会顶掉库内条目。 */
  function addCustomEntry(c, tag) {
    if (!c || typeof c.title !== 'string' || typeof c.content !== 'string' || !c.title.trim() || !c.content.trim()) return 'invalid';
    if (typeof c.id === 'string' && c.id &&
        (index[c.id] || state.custom.some(function (x) { return x.id === c.id; }))) return 'duplicate';
    var tags = Array.isArray(c.tags) ? c.tags : (typeof c.tags === 'string' ? c.tags.split(/[,，、]/) : []);
    /* 自建分类不能借用库内分类名：同名会让 buildModel 把条目塞进官方分类，
       看起来像可编辑的官方条目。「我的自定义」也不算自建分类（它是未分类条目的
       内部归属，只在「自定义」页出现），第三方文件带这个名时同样归入兜底。 */
    var category = safeCustomCategory(c.category);
    state.custom.push({
      id: (typeof c.id === 'string' && c.id) ? c.id : uniqueCustomId() + (tag || 'x').toString(36),
      title: c.title.trim().slice(0, 80), content: c.content,
      short: typeof c.short === 'string' ? c.short : '',
      tags: tags.filter(function (t) { return typeof t === 'string'; }).map(function (t) { return t.trim(); }).filter(Boolean).slice(0, 12),
      note: typeof c.note === 'string' ? c.note : '',
      category: category
    });
    return 'added';
  }

  /* 导入「自定义导出」格式的 JSON：只收进自定义条目，不动收藏。 */
  function importCustomJSON(data) {
    var added = 0, dup = 0;
    data.custom.forEach(function (c) {
      var r = addCustomEntry(c);
      if (r === 'added') added++;
      else if (r === 'duplicate') dup++;
    });
    if (!added) {
      toast(tb(dup ? '这些条目已经导入过，没有新增' : '文件中没有可导入的有效条目'));
      return;
    }
    store.set(LS.custom, state.custom);
    rebuild();
    renderCustomList();
    revealPrompt(state.custom[state.custom.length - added].id);
    toast(biValue(
      tIn('zh', '已导入 {n} 条提示词', { n: added }) + (dup ? tIn('zh', '，跳过 {n} 条已存在的', { n: dup }) : ''),
      tIn('en', '已导入 {n} 条提示词', { n: added }) + (dup ? tIn('en', '，跳过 {n} 条已存在的', { n: dup }) : '')));
  }

  /* 导入「收藏导出」格式的 JSON：id 在库内的恢复收藏（id 是稳定身份，标题可能已被库更新），
     库外的条目转入自定义并同时恢复收藏标记（它出自收藏导出，多半是自定义条目的收藏）；
     没有 id 但有标题正文的也收进自定义。 */
  function importFavJSON(data) {
    var arr = Array.isArray(data) ? data : data.prompts;
    var restored = 0, added = 0, dup = 0;
    arr.forEach(function (p, i) {
      if (!p || typeof p.title !== 'string' || !p.title.trim()) return;
      if (typeof p.id === 'string' && p.id && index[p.id]) {
        state.fav[p.id] = true;
        restored++;
      } else {
        var r = addCustomEntry(p, i);
        if (r === 'added') {
          added++;
          /* 没有 id 的条目也会生成新 id；恢复收藏要标记实际入库的那一条。 */
          state.fav[state.custom[state.custom.length - 1].id] = true;
        } else if (r === 'duplicate') {
          dup++;
        }
      }
    });
    if (!restored && !added) {
      toast(tb(dup ? '这些条目已经导入过，没有新增' : '文件中没有可导入的有效条目'));
      return;
    }
    store.set(LS.fav, state.fav);
    if (added) store.set(LS.custom, state.custom);
    rebuild();
    renderCustomList();
    toast(biValue(
      tIn('zh', '已恢复 {restored} 条收藏，新增 {added} 条自定义', { restored: restored, added: added }) +
        (dup ? tIn('zh', '，跳过 {n} 条已存在的', { n: dup }) : ''),
      tIn('en', '已恢复 {restored} 条收藏，新增 {added} 条自定义', { restored: restored, added: added }) +
        (dup ? tIn('en', '，跳过 {n} 条已存在的', { n: dup }) : '')));
  }

  function isShortTrailer(lines, index) {
    /* 简洁表达是导出条目里的末尾附加段。正文中间也可能原样出现
       「> 简洁表达：…」，后面还有正文时不能把它抽走。
       多行简洁表达紧接着写为 > 续行；只有这一小段连续引用行可以跳过。 */
    var continuation = true;
    for (var i = index + 1; i < lines.length; i++) {
      if (continuation && /^>\s?/.test(lines[i])) continue;
      continuation = false;
      if (/^##\s+/.test(lines[i])) return true;
      if (/^\s*$/.test(lines[i]) || /^---+\s*$/.test(lines[i])) continue;
      return false;
    }
    return true;
  }

  /* 元信息块以空行收尾：往后看，先遇到的非空行要么还是元信息行，
     要么就是正文。正文直接跟在元信息样式的行后面（中间没有空行）时，
     那一行是用户写的正文，不能当元信息吃掉——正文第一行写成
     「- 分类：…」并不罕见，吃掉就等于删了用户的字。
     文件末尾也没有空行收尾，同样当作正文处理，宁可多留一行。 */
  var META_LINE_RE = /^[-*]\s*(分类|类别|Category|标签|Tags|id|备注|Note)\s*[：:]/i;
  function metadataBlockCloses(lines, index) {
    for (var i = index + 1; i < lines.length; i++) {
      if (/^\s*$/.test(lines[i])) return true;          /* 空行：元信息块到此为止 */
      if (META_LINE_RE.test(lines[i])) continue;        /* 下一行还是元信息 */
      return false;                                    /* 正文：元信息块没收尾 */
    }
    return false;
  }

  /* 导出到 Markdown 时，行首的 # 要转义：导入按「## 开头就是新条目」切分，
     正文里真有一行以 ## 开头时，导出会被切成两条，导入就变成两条了。 */
  function mdEscapeBody(text) {
    return String(text).split(/\r\n?|\n/).map(function (line) {
      return /^#/.test(line) ? '\\' + line : line;
    }).join('\n');
  }

  /* 与 mdEscapeBody 对应：把转义过的行首 # 还原回来。
     顺带也把用户自己写的 \# 还原成 #，与 Markdown 本身的转义规则一致。 */
  function mdUnescapeBody(text) {
    return String(text).replace(/^\\#/gm, '#');
  }

  /* 解析本站导出的 Markdown（promptsToMarkdown 的格式）：
     每个 `## 标题` 是一条，元信息取「- 分类/标签/id/备注：」行，正文到
     `> 简洁表达：` 或下一个 `## ` / 文件头元信息为止，`---` 只作分隔。
     代码块内的 `##` 与元信息样式的行都是正文：与 build.py 一样做 fence 感知，
     否则正文带代码块的条目导出后再导入会被拆成两条。
     宽松兼容：没有元信息行也能只按标题 + 正文导入。 */
  function parseMarkdownPrompts(text) {
    var lines = text.split(/\r?\n/);
    var entries = [], cur = null;
    var inHeader = true;   /* 第一个条目标题之前的部分是文件头，直接跳过 */
    var fence = null;      /* 当前所在代码块的围栏标记（``` 或 ~~~） */
    var metadataDone = false, sawMetadata = false, readingShort = false;
    lines.forEach(function (line, lineIndex) {
      var fm = line.match(/^\s*(```|~~~)/);
      if (fm) {
        if (!fence) { fence = fm[1]; }
        else if (fm[1] === fence) { fence = null; }
      } else if (!fence && /^##\s+/.test(line)) {
        inHeader = false;
        if (cur && cur.title.trim() && cur.content.trim()) entries.push(cur);
        cur = { title: line.replace(/^##\s+/, '').trim(), category: '', tags: [], id: '', short: '', note: '', content: '' };
        metadataDone = false;
        sawMetadata = false;
        readingShort = false;
        return;
      }
      if (inHeader || !cur) return;
      if (fence) {   /* 代码块内：整行原样进正文，元信息与分隔线都不生效 */
        if (cur.content) cur.content += '\n';
        cur.content += line;
        return;
      }
      var m;
      /* 多行简洁表达的后续行仍以 > 开头，只能紧跟首行连续出现；
         遇到空行、分隔线或普通正文后立即结束，不能吞进后面的引用。 */
      if (readingShort) {
        if ((m = line.match(/^>\s?(.*)$/))) {
          cur.short += '\n' + m[1];
          return;
        }
        readingShort = false;
      }
      /* 导出文件在最后一行元信息后垫一个空行，这就是元信息区的明确终点。
         没有它时，正文第一行若恰好像「- 分类：…」也会被误当成元信息。 */
      if (!metadataDone && !cur.content && sawMetadata && /^\s*$/.test(line)) metadataDone = true;
      /* 分类、标签等元信息只可能位于正文之前。正文一旦开始，同形行都是原文，
         不能再静默改写分类、标签、id，或把这些行从正文里删掉。 */
      if (!metadataDone && !cur.content && metadataBlockCloses(lines, lineIndex)) {
        if ((m = line.match(/^[-*]\s*(分类|类别|Category)\s*[：:]\s*(.+)$/i))) {
          sawMetadata = true; cur.category = m[2].trim(); return;
        }
        if ((m = line.match(/^[-*]\s*(标签|Tags)\s*[：:]\s*(.+)$/i))) {
          sawMetadata = true;
          cur.tags = m[2].split(/[、,，]/).map(function (tag) { return tag.trim(); }).filter(Boolean); return;
        }
        if ((m = line.match(/^[-*]\s*id\s*[：:]\s*(\S+)\s*$/i))) {
          sawMetadata = true; cur.id = m[1]; return;
        }
        if ((m = line.match(/^[-*]\s*(备注|Note)\s*[：:]\s*(.+)$/i))) {
          sawMetadata = true; cur.note = m[2].trim(); return;
        }
      }
      if (cur.content && /^>\s*(简洁表达|Short version)\s*[：:]/i.test(line) && isShortTrailer(lines, lineIndex)) {
        cur.short = line.replace(/^>\s*(简洁表达|Short version)\s*[：:]\s*/i, '').trim();
        readingShort = true;
        return;
      }
      /* 「---」在导出格式里只作条目分隔：前一行是空行（元信息或正文之后垫的空行）。
         正文行紧贴的「---」（前一行非空）属于内容本身，不能丢。 */
      if (/^---+\s*$/.test(line)) {
        if (!cur.content || /\n$/.test(cur.content)) return;
      }
      if (cur.content) cur.content += '\n';
      cur.content += line;
    });
    if (cur && cur.title.trim() && cur.content.trim()) entries.push(cur);
    return entries.map(function (e) {
      e.content = mdUnescapeBody(e.content.trim());
      e.short = mdUnescapeBody(e.short.trim());
      return e;
    }).filter(function (e) { return !!e.content; });
  }

  function importMarkdown(text, mode, name) {
    var added = 0, restored = 0, dup = 0;
    var entries = parseMarkdownPrompts(text);
    if (!entries.length) {
      toast(tb('导入失败：{name} 里没有可识别的提示词条目', { name: name }));
      return;
    }
    /* 收藏导出与自定义导出的 Markdown 长一个样（都是 promptsToMarkdown 的格式），
       差别只在条目出处：含库内 id 的是收藏导出。custom 模式遇到库内 id 的条目，
       说明拿错了文件——库内条目收进自定义会顶掉官方条目，直接拦下提示换按钮。 */
    if (mode === 'custom' && entries.some(function (e) { return e.id && isLibraryId(e.id); })) {
      toast(tb('这像是收藏导出文件，请用「导入收藏」按钮'));
      return;
    }
    entries.forEach(function (e, i) {
      /* fav 模式：id 在库内就按收藏恢复（id 是稳定身份）；其余收进自定义。
         custom 模式：一律收进自定义，不设收藏标记（能走到这里说明没有库内 id）。 */
      if (mode !== 'custom' && e.id && index[e.id]) {
        state.fav[e.id] = true;
        restored++;
      } else {
        var r = addCustomEntry(e, i);
        if (r === 'added') {
          added++;
          /* 与 JSON 收藏导入一致：只有「导入收藏」里的库外条目保留收藏；
             「导入自定义」只是新增条目，不能顺手把它标成收藏。 */
          if (mode !== 'custom') state.fav[state.custom[state.custom.length - 1].id] = true;
        } else if (r === 'duplicate') dup++;
      }
    });
    if (!restored && !added) {
      toast(tb(dup ? '这些条目已经导入过，没有新增' : '文件中没有可识别的提示词条目'));
      return;
    }
    if (mode !== 'custom') store.set(LS.fav, state.fav);
    if (added) store.set(LS.custom, state.custom);
    rebuild();
    renderCustomList();
    if (mode === 'custom' && added) {
      /* 与 JSON 自定义导入一致：弹窗仍开着时先记待定位项，关闭后落到第一条新导入的卡片。 */
      revealPrompt(state.custom[state.custom.length - added].id);
    }
    if (mode === 'custom') {
      toast(biValue(
      tIn('zh', '已导入 {n} 条提示词', { n: added }) + (dup ? tIn('zh', '，跳过 {n} 条已存在的', { n: dup }) : ''),
      tIn('en', '已导入 {n} 条提示词', { n: added }) + (dup ? tIn('en', '，跳过 {n} 条已存在的', { n: dup }) : '')));
    } else {
      toast(biValue(
        tIn('zh', '已恢复 {restored} 条收藏，新增 {added} 条自定义', { restored: restored, added: added }) +
          (dup ? tIn('zh', '，跳过 {n} 条已存在的', { n: dup }) : ''),
        tIn('en', '已恢复 {restored} 条收藏，新增 {added} 条自定义', { restored: restored, added: added }) +
          (dup ? tIn('en', '，跳过 {n} 条已存在的', { n: dup }) : '')));
    }
  }

  /* 统一导入入口：按扩展名与内容分发到收藏或自定义。
     mode 是 'fav' 或 'custom'，两个导入按钮各认各的文件，选错会提示而不是静默混收。 */
  function importAny(file, mode) {
    if (file.size > 5 * 1024 * 1024) { toast(tb('文件超过 5 MB，请选择较小的文件')); return; }
    var isJSON = /\.json$/i.test(file.name) || file.type === 'application/json';
    var reader = new FileReader();
    reader.onload = function () {
      /* 去掉 BOM：Windows 上不少编辑器保存的文本带 BOM，
         JSON.parse 会直接抛错，Markdown 也会多出一个看不见的首字符 */
      var text = String(reader.result || '').replace(/^\uFEFF/, '');
      var data = null;
      if (!isJSON) {
        /* 扩展名不是 .json 时按内容判断：能整体解析成 JSON 就按 JSON 走 */
        try {
          var maybe = JSON.parse(text);
          if (isRecord(maybe) || Array.isArray(maybe)) data = maybe;
        } catch (e) { /* 不是 JSON，按 Markdown 处理 */ }
      } else {
        try { data = JSON.parse(text); }
        catch (e) { toast(tb('导入失败：文件格式不正确')); return; }
      }
      if (data !== null) { routeJSON(data, mode, file.name); return; }
      importMarkdown(text, mode, file.name);
    };
    reader.onerror = function () { toast(tb('读取文件失败，请重试')); };
    reader.readAsText(file);
  }

  /* JSON 数据按 mode 分发：形状与按钮不匹配时明确提示选错文件。
     收藏导出（{prompts: [...]} 或裸数组）在 custom 模式下不收，
     自定义导出（{custom: [...]})在 fav 模式下提示走「导入自定义」。 */
  function routeJSON(data, mode, name) {
    var isFavShape = Array.isArray(data) || (isRecord(data) && Array.isArray(data.prompts));
    var isCustomShape = isRecord(data) && Array.isArray(data.custom);
    if (mode === 'custom') {
      if (isFavShape) { toast(tb('这是收藏导出文件，请用「导入收藏」按钮')); return; }
      if (!isCustomShape) { toast(tb('导入失败：{name} 不是自定义导出文件', { name: name })); return; }
      importCustomJSON(data);
    } else {
      if (isCustomShape) { toast(tb('这是自定义导出文件，请用「导入自定义」按钮')); return; }
      if (!isFavShape) { toast(tb('导入失败：{name} 不是收藏导出文件', { name: name })); return; }
      importFavJSON(data);
    }
  }

  function rebuild() {
    buildModel();
    renderNav();
    resetView();
    render();
  }

  /* 定位到某一条提示词：切到它所在的分类、清掉搜索，并把渲染上限扩到足够显示它。
     分享链接与「保存后自动定位」都走这里，避免目标落在分页之外而找不到卡片。 */
  function revealPrompt(id) {
    var prompt = index[id];
    if (!prompt) return false;
    /* 弹窗里导入时背景仍是 inert：此时滚动/聚焦卡片既看不见，也会破坏弹窗隔离。
       先记唯一一个待定位项，关闭弹窗后再执行；连续导入以最后一次为准。 */
    if ($$('.modal').some(function (m) { return !m.hidden; })) {
      pendingRevealId = id;
      return true;
    }
    clearTimeout(searchTimer);
    state.q = '';
    elSearch.value = '';
    elSearchClear.hidden = true;
    if (elSearchKbd) elSearchKbd.hidden = false;
    /* 标签筛选也要一起清掉：定位某一条时若还挂着标签筛选，
       这条会被 filtered() 过滤掉，定位失败后弹「链接可能已失效」，
       而这条其实就在库里。 */
    state.tag = '';
    state.prevCat = '';
    /* 未分类的自定义条目（internal 兜底分类）落在「自定义」页显示 */
    var targetCat = prompt.catId && prompt.catId !== 'all' && prompt.catId !== 'fav'
      ? (getCategory(prompt.catId) && getCategory(prompt.catId).internal ? 'custom' : prompt.catId)
      : (prompt.custom ? 'custom' : 'all');
    if (targetCat !== 'all') state.cat = targetCat;
    resetView();
    var position = filtered().findIndex(function (p) { return p.id === id; });
    if (position < 0) return false;
    if (position >= state.limit) state.limit = position + 1;
    render();
    var cards = $$('.card', elGrid);
    var card = cards.filter(function (c) { return c.dataset.id === id; })[0];
    if (!card) return false;
    setKbdCard(card);
    /* 平滑滚动途中不能触发自动展开（哨兵一命中就重绘，目标卡片被销毁，
       滚动会停在过期坐标上），所以加跳转锁；锁到滚动停下来才放开。 */
    lockJump();
    card.scrollIntoView({ block: 'center', behavior: preferredScrollBehavior() });
    card.focus({ preventScroll: true });
    return true;
  }

  /* ---------- 弹层与焦点 ---------- */
  /* 弹层（或手机端抽屉）打开时把背景移出焦点顺序与读屏导航，关闭后恢复。
     两者的处理范围不同：弹层盖住整页，抽屉只盖住侧栏那一侧，
     所以抽屉打开时只屏蔽顶栏、引导区与内容区，侧栏本身与遮罩仍可交互。 */
  function syncBackgroundInert() {
    var modalOpen = $$('.modal').some(function (m) { return !m.hidden; });
    var drawerOpen = elSidebar.classList.contains('is-open');
    /* 弹层盖住整页：回顶按钮与跳转链接是 body 的直属子元素，
       不在这几个选择器里，不设 inert 的话它们照样能点、能被 Tab 到。 */
    var blocked = modalOpen ? ['.topbar', '.hero', '.layout', '#btn-top', '.skip-link']
      : drawerOpen ? ['.topbar', '.hero', '.main']
      : [];
    ['.topbar', '.hero', '.layout', '.main', '#btn-top', '.skip-link'].forEach(function (sel) {
      var el = $(sel);
      if (el) el.inert = blocked.indexOf(sel) >= 0;
    });
  }

  function openOverlay(m) {
    lastFocused = document.activeElement;
    m.hidden = false;
    document.body.style.overflow = 'hidden';
    syncBackgroundInert();
    setTimeout(function () {
      var close = m.querySelector('.modal-head [data-close]');
      if (close && m !== elModal) close.focus();
    }, 30);
  }

  function closeOverlay(m) {
    if (!m || m.hidden) return;
    var revealId = pendingRevealId;
    pendingRevealId = null;
    m.hidden = true;
    if (m === elModal) state.editing = null;
    var anotherOpen = $$('.modal').some(function (x) { return !x.hidden; });
    if (!anotherOpen && !elSidebar.classList.contains('is-open')) document.body.style.overflow = '';
    syncBackgroundInert();
    if (lastFocused && lastFocused.isConnected && lastFocused.focus) lastFocused.focus();
    lastFocused = null;
    /* 先恢复背景可交互状态，再定位弹窗内导入的条目；焦点最终落在目标卡片上。 */
    if (revealId && !anotherOpen && !elSidebar.classList.contains('is-open')) revealPrompt(revealId);
  }

  function trapFocus(e, container) {
    if (e.key !== 'Tab') return;
    var f = $$('a[href],button:not([disabled]),input:not([type="hidden"]),select,textarea,[tabindex]:not([tabindex="-1"])', container)
      .filter(function (x) { return x.offsetParent !== null && !x.disabled; });
    if (!f.length) return;
    var first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* ---------- 主题与语言 ---------- */
  function applyTheme(theme, persist) {
    if (theme !== 'light' && theme !== 'dark') theme = 'dark';
    document.documentElement.setAttribute('data-theme', theme);
    if (persist) store.set(LS.theme, theme);
    var meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'light' ? '#f5f6f8' : '#111111');
    var button = $('#btn-theme');
    /* 主题按钮的文案走界面字典：三段拼起来，中文是「切换到深色主题」，
       英文是 'Switch to ' + 'dark' + ' theme'。原来这里写死两种语言，
       字典里的对应条目就成了没人用的死键。 */
    var colorKey = theme === 'light' ? '深色' : '浅色';
    var label = biPlain(
      tIn('zh', '切换到') + tIn('zh', colorKey) + tIn('zh', '主题'),
      tIn('en', '切换到') + tIn('en', colorKey) + tIn('en', '主题'));
    button.setAttribute('aria-label', label);
    button.title = label;
    button.querySelector('use').setAttribute('href', theme === 'light' ? '#i-moon' : '#i-sun');
  }

  function applyStaticLanguage() {
    $$('[data-i18n]').forEach(function (node) {
      /* <option> 只按纯文字渲染：塞进去的标记会被抹平，中英之间得自己留分隔 */
      if (node.tagName === 'OPTION') node.textContent = ta(node.getAttribute('data-i18n'));
      else node.innerHTML = tb(node.getAttribute('data-i18n'));
    });
    ['placeholder', 'aria-label', 'title'].forEach(function (attr) {
      $$('[data-i18n-' + attr + ']').forEach(function (node) {
        node.setAttribute(attr, ta(node.getAttribute('data-i18n-' + attr)));
      });
    });
    $$('[data-i18n-desc]').forEach(function (node) {
      /* data-desc 存中文原文：英文从界面字典现取，两种档位都能对照 */
      node.setAttribute('data-desc', tIn('zh', node.getAttribute('data-i18n-desc')));
    });

    var titleKey = 'GUAN 提示词库 · 按场景分类的常用提示词';
    document.title = titleText(titleKey);
    var descriptions = {
      'meta[name="description"]': '个人整理的提示词库：从工程实现到学术写作，反复验证过的提示词按场景分类，支持多关键词搜索、一键复制、收藏与自定义，无需登录。',
      'meta[property="og:title"]': titleKey,
      'meta[property="og:description"]': '从工程实现到学术写作，反复验证过的提示词按场景分类，搜索即取、复制即用，无需登录。',
      'meta[property="og:image:alt"]': 'GUAN 提示词库 · 常用智能体提示词分类检索',
      'meta[name="twitter:title"]': titleKey,
      'meta[name="twitter:description"]': '从工程实现到学术写作，反复验证过的提示词按场景分类，搜索即取、复制即用，无需登录。'
    };
    Object.keys(descriptions).forEach(function (selector) {
      var node = $(selector);
      if (!node) return;
      var key = descriptions[selector];
      /* 标题类中英并列（对照页的标题是双语并排的），描述与图片说明留中文 */
      var isTitle = selector === 'meta[property="og:title"]' || selector === 'meta[name="twitter:title"]';
      node.setAttribute('content', isTitle ? titleText(key) : t(key));
    });
    var locale = $('meta[property="og:locale"]');
    if (locale) locale.setAttribute('content', state.lang === 'en' ? 'en_US' : 'zh_CN');
    var keywords = $('meta[name="keywords"]');
    if (keywords) keywords.setAttribute('content', state.lang === 'en'
      ? 'prompt,prompt library,AI,agents,Claude,categories,copy'
      : '提示词,prompt,AI,智能体,Claude,分类,复制');
  }

  function applyLanguage(lang) {
    state.lang = (lang === 'en' || lang === 'both') ? lang : 'zh';
    /* 标签中英各一套，换语言后旧的标签名对不上条目，标签筛选要跟着清掉 */
    state.tag = '';
    state.prevCat = '';   /* 旧档位的分类名换了语言也不作数，别再还回去 */
    document.documentElement.setAttribute('lang', state.lang === 'en' ? 'en' : 'zh-Hans');
    /* 当前档位也记在根元素上：样式按档位微调（如双语档下侧栏允许折行） */
    document.documentElement.setAttribute('data-lang', state.lang);
    applyStaticLanguage();
    applyLangToggle();

    applyTheme(document.documentElement.getAttribute('data-theme'), false);
    buildModel();
    renderNav();
    render(true);
    renderBlockOptions();
    updateOptionSummary();
    if (!elModal.hidden) {
      var editing = !!state.editing;
      $('#modal-title').innerHTML = tb(editing ? '编辑提示词' : '新建提示词');
      $('#cm-save').innerHTML = tb(editing ? '保存修改' : '保存提示词');
      renderCustomList();
    }
  }

  /* ---------- 工具 ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function escapeRegExp(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }

  function hl(text, terms) {
    text = String(text == null ? '' : text);
    if (!terms.length) return esc(text);
    var pattern = terms.slice().sort(function (a, b) { return b.length - a.length; }).map(escapeRegExp).join('|');
    if (!pattern) return esc(text);
    var re = new RegExp(pattern, 'gi');
    var out = '', last = 0, match;
    while ((match = re.exec(text)) !== null) {
      out += esc(text.slice(last, match.index)) + '<mark>' + esc(match[0]) + '</mark>';
      last = match.index + match[0].length;
      if (match[0].length === 0) re.lastIndex++;
    }
    return out + esc(text.slice(last));
  }

  /* 提示条：内容是 HTML（双语档里中英并列），用 innerHTML 写进去。 */
  function toast(msg) {
    elToast.querySelector('span').innerHTML = msg;
    elToast.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { elToast.classList.remove('is-on'); }, 2000);
  }

  /* ---------- 移动端分类抽屉 ---------- */
  /* 回顶按钮与移动端抽屉互斥：抽屉打开时按钮悬在遮罩上方，点了会滚顶而抽屉不动。
     scroll 监听与抽屉开合两处都要刷新，所以定义在模块级。 */
  function syncTopBtn() {
    var show = window.scrollY > 700 && !elSidebar.classList.contains('is-open');
    elTop.hidden = !show;
    elTop.classList.toggle('is-on', show);
  }

  function syncSidebarAccessibility() {
    var mobile = window.innerWidth <= 1180;
    var open = mobile && elSidebar.classList.contains('is-open');
    elSidebar.inert = mobile && !open;
    if (mobile && !open) elSidebar.setAttribute('aria-hidden', 'true');
    else elSidebar.removeAttribute('aria-hidden');
    if (open) {
      elSidebar.setAttribute('role', 'dialog');
      elSidebar.setAttribute('aria-modal', 'true');
    } else {
      elSidebar.removeAttribute('role');
      elSidebar.removeAttribute('aria-modal');
    }
    /* 抽屉是模态层：背景（顶栏、引导区、内容区）同步移出焦点顺序与读屏导航 */
    syncBackgroundInert();
  }

  function openSidebar() {
    elSidebar.classList.add('is-open');
    elBackdrop.hidden = false;
    document.body.style.overflow = 'hidden';
    $('#btn-mobile-menu').setAttribute('aria-expanded', 'true');
    syncSidebarAccessibility();
    syncTopBtn();
    setTimeout(function () { $('#btn-sidebar-close').focus(); }, 30);
  }

  function closeSidebar(restoreFocus) {
    var wasOpen = elSidebar.classList.contains('is-open');
    elSidebar.classList.remove('is-open');
    elBackdrop.hidden = true;
    $('#btn-mobile-menu').setAttribute('aria-expanded', 'false');
    if (wasOpen && !$$('.modal').some(function (m) { return !m.hidden; })) document.body.style.overflow = '';
    /* 先解除顶栏 inert，再还焦点；顺序反过来时浏览器会拒绝聚焦菜单按钮。 */
    syncSidebarAccessibility();
    syncTopBtn();
    if (wasOpen && restoreFocus !== false) $('#btn-mobile-menu').focus();
  }

  /* ---------- 键盘 ---------- */
  /* 卡片高亮（is-kbd）始终跟随真实焦点：只有当前持有焦点的卡片才算「选中」。
     点击空白处后焦点离开网格，高亮随之消失，不会有一张卡片一直保持选中态。 */
  function setKbdCard(card) {
    var cards = $$('.card', elGrid);
    state.focusIndex = card ? cards.indexOf(card) : -1;
    state.focusId = card ? card.dataset.id : null;
    cards.forEach(function (c) { c.classList.toggle('is-kbd', c === card); });
  }

  /* 依据当前焦点重新同步高亮：焦点落在卡片上就高亮该卡片，
     焦点在卡片之外（含点空白处）就清掉高亮。 */
  function syncKbdCard() {
    var active = document.activeElement;
    var card = active && active.closest ? active.closest('.card') : null;
    if (!card || !elGrid.contains(card)) card = null;
    setKbdCard(card);
  }

  function focusCard(card) {
    var cards = $$('.card', elGrid);
    if (cards.indexOf(card) < 0) return;
    setKbdCard(card);
    card.focus({ preventScroll: true });
    card.scrollIntoView({ block: 'nearest', behavior: preferredScrollBehavior() });
  }

  function moveFocus(delta) {
    var cards = $$('.card', elGrid);
    if (!cards.length) return;
    var cur = focusedCard();
    var pos = cur ? cards.indexOf(cur) : state.focusIndex;
    if (pos < 0) pos = delta > 0 ? 0 : cards.length - 1;
    else pos = (pos + delta + cards.length) % cards.length;
    focusCard(cards[pos]);
  }

  /* 网格用 CSS Grid 排布，DOM 顺序与视觉行一致（先左右排满一行，再往下）。
     卡片高度不等，同一视觉行的卡片顶端对齐，所以按「顶端坐标」分行。
     鼠标停在某张卡上时它会整体上移 2px，顶端坐标不再与其他卡齐平——
     直接按坐标相等分组会把悬停的那张单拆成一行，方向键于是跳错行。
     所以留一点容差，把仍在同一视觉行的卡片算作一行。 */
  var ROW_TOLERANCE = 8;
  function gridRows(grid) {
    var rows = [];
    $$('.card', grid).forEach(function (c) {
      var top = Math.round(c.getBoundingClientRect().top);
      var row = null;
      for (var i = 0; i < rows.length; i++) {
        if (Math.abs(rows[i].top - top) <= ROW_TOLERANCE) { row = rows[i]; break; }
      }
      if (!row) { row = { top: top, items: [] }; rows.push(row); }
      row.items.push(c);
    });
    rows.sort(function (a, b) { return a.top - b.top; });
    rows.forEach(function (r) {
      r.items.sort(function (a, b) {
        return a.getBoundingClientRect().left - b.getBoundingClientRect().left;
      });
    });
    return rows;
  }

  /* 上下方向键：跳到相邻视觉行里横向位置最接近的那张卡 */
  function moveFocusRow(dir) {
    var cards = $$('.card', elGrid);
    if (!cards.length) return;
    var cur = focusedCard();
    if (!cur) { focusCard(cards[0]); return; }

    var grid = cur.closest('.grid') || elGrid;
    var rows = gridRows(grid);
    if (rows.length < 2) return;

    var ri = -1;
    rows.forEach(function (r, i) { if (r.items.indexOf(cur) >= 0) ri = i; });
    if (ri < 0) { focusCard(cur); return; }

    var target = rows[ri + dir];
    if (!target) return;                       /* 已到最上/最下一行，保持不动 */

    var curLeft = cur.getBoundingClientRect().left;
    var best = null, bestDist = Infinity;
    target.items.forEach(function (c) {
      var d = Math.abs(c.getBoundingClientRect().left - curLeft);
      if (d < bestDist) { bestDist = d; best = c; }
    });
    if (best) focusCard(best);
  }

  /* 左右方向键：在当前视觉行内左右移动；单列布局（手机）时按整体顺序前后走 */
  function moveFocusColumn(dir) {
    var cards = $$('.card', elGrid);
    if (!cards.length) return;
    var cur = focusedCard();
    if (!cur) { focusCard(cards[0]); return; }   /* 尚未选中任何卡片：从第一张进入 */

    var grid = cur.closest('.grid') || elGrid;
    var rows = gridRows(grid);
    if (rows.length < 1) return;

    var row = null;
    rows.forEach(function (r) { if (r.items.indexOf(cur) >= 0) row = r; });
    if (!row) { focusCard(cur); return; }

    if (row.items.length < 2) {                 /* 单列：上下即左右 */
      moveFocus(dir);
      return;
    }

    var ci = row.items.indexOf(cur);
    var target = row.items[ci + dir];
    if (!target) return;                       /* 已到本行最左/最右，保持不动 */
    focusCard(target);
  }

  function focusedCard() {
    var active = document.activeElement;
    if (active && active.closest) {
      var holder = active.closest('.card');
      if (holder && elGrid.contains(holder)) return holder;
    }
    var cards = $$('.card', elGrid);
    return state.focusIndex >= 0 && cards[state.focusIndex] ? cards[state.focusIndex] : null;
  }

  function clearSearch() {
    clearTimeout(searchTimer);
    /* 清空搜索回到搜索前的那一档（分类／收藏／自定义）：
       搜索是临时接管范围，清完就该还回去，否则用户得自己再点一次侧栏。 */
    if (state.prevCat) {
      state.cat = state.prevCat;
      state.prevCat = '';
    }
    setSearch('', false);
  }

  /* ---------- 事件绑定 ---------- */
  function bind() {
    elSearch.addEventListener('input', function () {
      state.q = elSearch.value;
      elSearchClear.hidden = !state.q;
      if (elSearchKbd) elSearchKbd.hidden = !!state.q;
      /* 搜索默认全局：一开始输入就退出分类/收藏/自定义范围，在全部条目里搜；
         退之前把当前这一档记下来，清空搜索时好还回去。 */
      if (state.q.trim()) {
        if (state.cat !== 'all' && !state.prevCat) state.prevCat = state.cat;
        state.cat = 'all';
      }
      resetView();
      clearTimeout(searchTimer);
      searchTimer = setTimeout(function () {
        render();
        ensureContentVisible();
      }, 120);
    });
    elSearchClear.addEventListener('click', function () { clearSearch(); elSearch.focus(); });
    $('#empty-reset').addEventListener('click', function () {
      state.cat = 'all';
      state.tag = '';
      /* 先把「搜索前那一档」的记号作废：clearSearch() 会把范围还回去，
         不清掉的话点这个按钮停在原来的分类（我的收藏等），范围根本没清。
         docs/site.md 写的也是「清空搜索后停在全部提示词」。 */
      state.prevCat = '';
      clearSearch();
    });

    elNav.addEventListener('click', function (ev) {
      var button = ev.target.closest('[data-cat]');
      if (button) chooseCategory(button.dataset.cat);
    });
    $('#btn-fav').addEventListener('click', function () {
      chooseCategory(state.cat === 'fav' ? 'all' : 'fav');
    });

    elFilterBar.addEventListener('click', function (ev) {
      /* 范围一组单选：点一下直接切过去 */
      var scope = ev.target.closest('[data-scope]');
      if (scope) { switchScope(scope.dataset.scope); return; }
      var btn = ev.target.closest('[data-clear]');
      if (btn) clearFilter(btn.dataset.clear);
    });

    elTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: preferredScrollBehavior() });
    });
    /* 滚动接近文档底部的兜底推进：快速滚动/拖动滚动条时，中间的哨兵可能在
       预载线里停留过短被跳过、随后落在视口上方（rootMargin 只向下）而再无机会
       触发——这时靠「距底不足 4 屏」直接推进，滚动流不会卡住。
       scroll 事件是边沿驱动（瞬移只发一次，可能恰好落在哨兵回调的节流窗口里
       被丢弃），所以触发后短轮询几次把推进续上。 */
    var bottomTimer = 0;
    function nearBottom(screens) {
      var left = document.body.scrollHeight - window.innerHeight - window.scrollY;
      return left <= window.innerHeight * (screens || 4);
    }
    function bottomFallback() {
      state.limit += PAGE_SIZE;
      render(true);   /* 追加内容，保留键盘用户正在看的那张卡 */
    }
    function syncScroll() {
      syncTopBtn();
      /* 分区跳转的平滑滚动途中：不推进内容（会重绘、毁掉目标节点），
         滚动停下来后自动展开才恢复 */
      if (jumpLock) {
        unlockJumpOnIdle();
        clearInterval(bottomTimer);
        return;
      }
      if (elLoadMore.hidden || elSidebar.classList.contains('is-open') || !nearBottom()) {
        clearInterval(bottomTimer);
        return;
      }
      /* 这里不再直接推进：scroll 事件来得比补页快，一次快速滚动能出几十个
         事件，每翻一页就把整个网格重画一遍，页面会凭空长出几百张卡片。
         推进交给下面的轮询——它每轮重新量「距底」，补完一批用户就离底远了，
         自然收住。 */
      var tries = 0;
      clearInterval(bottomTimer);
      bottomTimer = setInterval(function () {
        /* 每轮都重新量一次「距底」：推进会让文档变长、用户离新内容更远，
           这时若还连着补，用户会看到页面凭空长出几百张卡片（一次滚到底
           曾补到 216 张、页面长到四万多像素）。真正需要续推时，哨兵会在
           用户滚到新内容时接手，这里只在「仍贴着底」时再补一批。 */
        if (jumpLock || ++tries > 8 || elLoadMore.hidden ||
            elSidebar.classList.contains('is-open') || !nearBottom(1)) {
          clearInterval(bottomTimer);
          return;
        }
        bottomFallback();
      }, 140);
    }
    window.addEventListener('scroll', syncScroll, { passive: true });

    /* 卡片高亮跟随真实焦点：焦点进到某张卡片就选中它，焦点离开网格（例如点击空白区域）
       就取消选中，不会有一张卡片一直保持高亮。
       focusout 延到下一轮再读 activeElement，避免卡片被重绘移除时误判。 */
    elGrid.addEventListener('focusin', function () { syncKbdCard(); });
    elGrid.addEventListener('focusout', function () {
      setTimeout(syncKbdCard, 0);
    });

    elGrid.addEventListener('click', function (ev) {
      /* 目录的分类 chips：点进对应分类页（与侧栏点分类同一路径） */
      var chip = ev.target.closest('.all-map [data-cat]');
      if (chip) { chooseCategory(chip.dataset.cat); return; }
      /* 「换一批」：换一副随机顺序，卡片整体重排 */
      var re = ev.target.closest('[data-act="reshuffle"]');
      if (re) {
        browseSeed = (Math.random() * 0xffffffff) >>> 0;
        resetView();
        render();
        scrollToRandomBar();
        return;
      }
      var card = ev.target.closest('.card');
      if (!card) return;
      var p = index[card.dataset.id];
      if (!p) return;
      var tag = ev.target.closest('[data-tag]');
      if (tag) {
        toggleTag(tag.dataset.tag);
        return;
      }
      var btn = ev.target.closest('[data-act]');
      if (!btn) return;
      var act = btn.dataset.act;
      if (act === 'copy') doCopy(p, card, 'full');
      else if (act === 'copy-short') doCopy(p, card, 'short');
      else if (act === 'fav') toggleFav(p);
      else if (act === 'share') sharePrompt(p);
      else if (act === 'edit') openCustom(p);
      else if (act === 'del') removeCustom(p);
    });

    $('#btn-used-sort').addEventListener('click', function () {
      state.usedSort = !state.usedSort;
      store.set(LS.sort, state.usedSort ? 'used' : 'default');
      resetView();
      render();
      ensureContentVisible();
    });

    $('#btn-load-more').addEventListener('click', function () {
      state.limit += PAGE_SIZE;
      render();
    });

    $('#btn-copy-options').addEventListener('click', function () {
      var opening = elCopyPanel.hidden;
      elCopyPanel.hidden = !opening;
      $('#btn-copy-options').setAttribute('aria-expanded', opening ? 'true' : 'false');
      if (opening && !elExportPanel.hidden) {
        elExportPanel.hidden = true;
        $('#btn-export').setAttribute('aria-expanded', 'false');
      }
    });
    elPrefix.addEventListener('change', function () {
      saveOptions();
      syncCustomInputs();
      if (state.opts.prefix === '__custom') elPrefixCustom.focus();
    });
    elBlock.addEventListener('change', function () {
      saveOptions();
      syncCustomInputs();
      if (state.opts.block === '__custom') elBlockCustom.focus();
    });
    elPrefixCustom.addEventListener('input', saveOptions);
    elBlockCustom.addEventListener('input', saveOptions);
    $('#btn-reset-options').addEventListener('click', function () {
      elPrefix.value = '';
      elBlock.value = '';
      elPrefixCustom.value = '';
      elBlockCustom.value = '';
      state.opts.prefix = '';
      state.opts.block = '';
      state.opts.customPrefix = '';
      state.opts.customBlock = '';
      saveOptions();
      syncCustomInputs();
      toast(tb('已恢复默认复制方式'));
    });

    /* 导出面板与复制设置面板互斥，避免两个面板同时占据注意力 */
    $('#btn-export').addEventListener('click', function () {
      var opening = elExportPanel.hidden;
      elExportPanel.hidden = !opening;
      $('#btn-export').setAttribute('aria-expanded', opening ? 'true' : 'false');
      if (opening) {
        if (!elCopyPanel.hidden) {
          elCopyPanel.hidden = true;
          $('#btn-copy-options').setAttribute('aria-expanded', 'false');
        }
        updateExportNote();
      }
    });
    $('#btn-export-close').addEventListener('click', function () {
      elExportPanel.hidden = true;
      $('#btn-export').setAttribute('aria-expanded', 'false');
      $('#btn-export').focus();
    });
    $('#btn-export-fav-md').addEventListener('click', function () { exportFav('md'); });
    $('#btn-export-fav-json').addEventListener('click', function () { exportFav('json'); });
    $('#btn-export-custom-md').addEventListener('click', function () { exportCustomMd(); });
    $('#btn-export-custom').addEventListener('click', function () { exportCustom(); });
    $('#btn-import-fav').addEventListener('click', function () { $('#import-file-fav').click(); });
    $('#btn-import-custom').addEventListener('click', function () { $('#import-file-custom').click(); });
    $('#import-file-fav').addEventListener('change', function (e) {
      if (e.target.files && e.target.files[0]) importAny(e.target.files[0], 'fav');
      e.target.value = '';
    });
    $('#import-file-custom').addEventListener('change', function (e) {
      if (e.target.files && e.target.files[0]) importAny(e.target.files[0], 'custom');
      e.target.value = '';
    });

    $('#btn-custom').addEventListener('click', function () { openCustom(null); });
    $('#custom-form').addEventListener('submit', saveCustom);
    $('#cm-export').addEventListener('click', exportCustom);
    $('#cm-import').addEventListener('click', function () { $('#cm-file').click(); });
    $('#cm-file').addEventListener('change', function (e) {
      if (e.target.files && e.target.files[0]) importAny(e.target.files[0], 'custom');
      e.target.value = '';
    });

    $('#btn-language').addEventListener('click', function () {
      /* 语言钮是个真链接：点下去就是一次整页跳转（每个地址只带自己那种语言的数据，
         页面不必同时揣着两种语言的正文）。跳转前把滚动位置存一下，
         新页面画完再放回去，免得读到一半换语言要重新滚。 */
      saveScrollForLangSwitch();
    });
    $('#btn-theme').addEventListener('click', function () {
      applyTheme(document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light', true);
    });
    $('#btn-help').addEventListener('click', function () { openOverlay(elHelp); });
    $('#btn-mobile-menu').addEventListener('click', function () {
      if (elSidebar.classList.contains('is-open')) closeSidebar(); else openSidebar();
    });
    $('#btn-sidebar-close').addEventListener('click', function () { closeSidebar(); });
    elBackdrop.addEventListener('click', function () { closeSidebar(); });

    $$('[data-close]').forEach(function (b) {
      b.addEventListener('click', function () { closeOverlay(b.closest('.modal')); });
    });
    $$('.modal').forEach(function (m) {
      m.addEventListener('keydown', function (e) { trapFocus(e, m); });
    });
    elSidebar.addEventListener('keydown', function (e) {
      if (elSidebar.classList.contains('is-open')) trapFocus(e, elSidebar);
    });

    document.addEventListener('keydown', function (e) {
      var openModals = $$('.modal').filter(function (m) { return !m.hidden; });
      var openModal = openModals[openModals.length - 1];
      if (openModal) {
        if (e.key === 'Escape') {
          e.preventDefault();
          closeOverlay(openModal);
        }
        return;
      }
      /* 移动端抽屉是模态层：除 Esc（用于关闭抽屉）外不响应全局快捷键，
         免得焦点与复制/收藏动作落到抽屉背后看不见的卡片上。 */
      if (elSidebar.classList.contains('is-open') && e.key !== 'Escape') return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        elSearch.focus();
        elSearch.select();
        return;
      }
      /* 其余带修饰键的组合（Ctrl+C / Ctrl+F 等）一律交还浏览器，
         避免劫持原生复制与查找。Shift 不在此列：? 本身就是 Shift+/。 */
      if (e.ctrlKey || e.metaKey || e.altKey) return;

      if (e.key === 'Escape') {
        if (elSidebar.classList.contains('is-open')) { closeSidebar(); return; }
        if (!elCopyPanel.hidden) {
          elCopyPanel.hidden = true;
          $('#btn-copy-options').setAttribute('aria-expanded', 'false');
          $('#btn-copy-options').focus();
          return;
        }
        if (!elExportPanel.hidden) {
          elExportPanel.hidden = true;
          $('#btn-export').setAttribute('aria-expanded', 'false');
          $('#btn-export').focus();
          return;
        }
        if (state.q || document.activeElement === elSearch) { clearSearch(); elSearch.blur(); }
        return;
      }

      var tag = (e.target.tagName || '').toLowerCase();
      var typing = tag === 'input' || tag === 'textarea' || tag === 'select' || e.target.isContentEditable;
      if (typing) return;
      var interactive = typing || tag === 'button' || tag === 'a';

      if (e.key === '/') { e.preventDefault(); elSearch.focus(); elSearch.select(); return; }
      if (e.key === '?') { e.preventDefault(); openOverlay(elHelp); return; }
      if (e.key === 'ArrowDown') { e.preventDefault(); moveFocusRow(1); return; }
      if (e.key === 'ArrowUp') { e.preventDefault(); moveFocusRow(-1); return; }
      if (e.key === 'ArrowRight') { e.preventDefault(); moveFocusColumn(1); return; }
      if (e.key === 'ArrowLeft') { e.preventDefault(); moveFocusColumn(-1); return; }
      if (interactive) return;
      var card = focusedCard();
      if (!card) return;
      var p = index[card.dataset.id];
      if (!p) return;
      if (e.key.toLowerCase() === 'c') { e.preventDefault(); doCopy(p, card, 'short'); }
      else if (e.key.toLowerCase() === 'f') { e.preventDefault(); toggleFav(p); }
    });

    window.addEventListener('resize', function () {
      if (window.innerWidth > 1180 && elSidebar.classList.contains('is-open')) closeSidebar(false);
      else { syncSidebarAccessibility(); syncTopBtn(); }
    });
    window.addEventListener('hashchange', openHash);
  }

  function openHash() {
    var hash = location.hash.slice(1);
    if (!hash) return;
    var id;
    try { id = decodeURIComponent(hash); } catch (e) { return; }
    /* 跳转主内容的页内锚点不是提示词分享链接；交给浏览器原生定位，
       否则按「跳到主要内容」后还会弹出一条链接失效的错误提示。 */
    if (id === 'main') return;
    /* 分享链接里的 id 找不到（条目被删、链接过期、抄错了）要说一声，
       否则页面停在首页，用户以为链接没生效。 */
    if (!revealPrompt(id)) toast(tb('没有找到这条提示词，链接可能已失效'));
  }

  /* ---------- 初始化 ---------- */
  function init() {
    blockList = [];
    DATA.categories.forEach(function (c) {
      c.prompts.forEach(function (p) {
        if ((p.tags || []).indexOf('指令块') >= 0) {
          var en = DATA.en && DATA.en.prompts && DATA.en.prompts[p.id];
          blockList.push({ id: p.id, title: p.title, content: p.content, en: en || null });
        }
      });
    });

    applyTheme(store.get(LS.theme, 'dark'), false);
    /* 下拉值非法（如旧版本残留）时回退为不加命令；'__custom' 始终合法 */
    elPrefix.value = state.opts.prefix === '__custom' || Array.prototype.some.call(elPrefix.options, function (option) {
      return option.value === state.opts.prefix;
    }) ? state.opts.prefix : '';
    state.opts.prefix = elPrefix.value;
    elBlockCustom.value = state.opts.customBlock;
    renderBlockOptions();
    /* HTML 里 search-kbd 初始 hidden 防 JS 失效时与清空按钮重叠，这里按实际内容恢复显隐 */
    if (elSearchKbd) elSearchKbd.hidden = !!elSearch.value;

    /* 引导区的数字由 renderNav 按库里的真实条数写，这里不再重复设置 */

    applyLanguage(state.lang);
    syncSidebarAccessibility();
    bind();
    openHash();
    /* 换语言整页跳转过来时，把跳转前的滚动位置放回去 */
    restoreScrollAfterLangSwitch();
  }

  init();
})();
