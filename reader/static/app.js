// ====================================================
// АВТОРИЗАЦИЯ И СОСТОЯНИЕ
// ====================================================

let authToken = sessionStorage.getItem("auth_token") || null;
let currentUsername = sessionStorage.getItem("auth_user") || null;
let currentDisplayName = sessionStorage.getItem("auth_display") || null;
let isRegisterMode = false;
let isTelegramMiniApp = false;

function getTelegramWebApp() {
      return window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
}

function detectTelegramMiniApp() {
      const tg = getTelegramWebApp();
      return Boolean(tg && tg.initData);
}

function showModal(el) {
      if (!el) return;
      el.hidden = false;
      el.classList.add("is-open");
}

function hideModal(el) {
      if (!el) return;
      el.classList.remove("is-open");
      el.hidden = true;
}

function applyTelegramChrome() {
      const tg = getTelegramWebApp();
      if (!tg) return;

      tg.ready();
      tg.expand();

      if (typeof tg.disableVerticalSwipes === "function") {
            tg.disableVerticalSwipes();
      }

      const p = tg.themeParams || {};
      const root = document.documentElement;
      if (p.bg_color) {
            root.style.setProperty("--bg-app", p.bg_color);
            document.body.style.background = p.bg_color;
            if (typeof tg.setBackgroundColor === "function") tg.setBackgroundColor(p.bg_color);
            if (typeof tg.setHeaderColor === "function") tg.setHeaderColor(p.bg_color);
      }
      if (p.secondary_bg_color) root.style.setProperty("--bg-card", p.secondary_bg_color);
      if (p.text_color) root.style.setProperty("--text-main", p.text_color);
      if (p.hint_color) root.style.setProperty("--text-muted", p.hint_color);
      if (p.button_color) root.style.setProperty("--primary", p.button_color);

      if (tg.viewportStableHeight) {
            root.style.setProperty("--tg-viewport-stable-height", `${tg.viewportStableHeight}px`);
      }
      tg.onEvent("viewportChanged", () => {
            if (tg.viewportStableHeight) {
                  root.style.setProperty("--tg-viewport-stable-height", `${tg.viewportStableHeight}px`);
            }
      });
}

async function loginWithTelegram() {
      const tg = getTelegramWebApp();
      if (!tg || !tg.initData) return false;

      const res = await fetch("/api/auth/telegram", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ init_data: tg.initData }),
      });

      const data = await res.json();
      if (!res.ok) {
            throw new Error(data.detail || "Не удалось войти через Telegram");
      }

      authToken = data.access_token;
      currentUsername = data.username;
      currentDisplayName = data.display_name || data.username;
      sessionStorage.setItem("auth_token", authToken);
      sessionStorage.setItem("auth_user", currentUsername);
      sessionStorage.setItem("auth_display", currentDisplayName);
      return true;
}

// Универсальная обертка для fetch с авторизацией
async function apiFetch(url, options = {}) {
      options.headers = options.headers || {};
      if (authToken) {
            options.headers["Authorization"] = `Bearer ${authToken}`;
      }

      // Вызываем нативный fetch браузера
      const res = await fetch(url, options);

      if (res.status === 401) {
            if (isTelegramMiniApp) {
                  try {
                        await loginWithTelegram();
                        options.headers["Authorization"] = `Bearer ${authToken}`;
                        return fetch(url, options);
                  } catch (_) {
                        throw new Error("Не удалось авторизоваться через Telegram");
                  }
            }
            logout();
            throw new Error("Требуется авторизация");
      }
      return res;
}

function toggleUserMenu(e) {
      if (e) e.stopPropagation();
      const pop = document.getElementById("userPop");
      if (pop) pop.hidden = !pop.hidden;
      if (pop && !pop.hidden) { closeSourceMenu(); refreshKeyStatuses(); }
}
async function refreshKeyStatuses() {
      for (const [id, url] of [["keyStatusGemini", "/api/auth/api-key"], ["keyStatusLara", "/api/auth/lara"]]) {
            const el = document.getElementById(id);
            if (!el) continue;
            try {
                  const res = await apiFetch(url);
                  const ok = res.ok && (await res.json()).configured;
                  el.textContent = ok ? "Сохранён" : "Добавить";
                  el.className = "key-status " + (ok ? "ok" : "add");
            } catch (e) { el.textContent = ""; }
      }
}
document.addEventListener("click", (e) => {
      const pop = document.getElementById("userPop");
      if (pop && !pop.hidden && !e.target.closest("#userChipWrap")) pop.hidden = true;
});

function updateUserChip() {
      const wrap = document.getElementById("userChipWrap");
      const authBtn = document.getElementById("btnAuthAction");
      const pop = document.getElementById("userPop");
      const name = currentDisplayName || currentUsername || "";
      const logged = !!(authToken && name);
      if (wrap) wrap.hidden = !logged;
      if (authBtn) authBtn.style.display = logged ? "none" : "";
      if (pop && !logged) pop.hidden = true;
      if (!logged) return;
      const letter = name.trim().charAt(0).toUpperCase() || "?";
      document.getElementById("userAvatar").innerText = letter;
      document.getElementById("userAvatarLg").innerText = letter;
      document.getElementById("userChipName").innerText = name;
      document.getElementById("userPopName").innerText = name;
      document.getElementById("userPopLogout").innerText = isTelegramMiniApp ? "Закрыть" : "Выйти";
}

function checkAuthUI() {
      _checkAuthUIInner();
      updateUserChip();
}

function _checkAuthUIInner() {
      const modal = document.getElementById("authModal");
      const userLabel = document.getElementById("displayUsername");
      const authBtn = document.getElementById("btnAuthAction");
      const btnToggleAuth = document.getElementById("btnToggleAuthMode");


      if (isTelegramMiniApp) {
            hideModal(modal);
            if (btnToggleAuth) btnToggleAuth.style.display = "none";
            if (authBtn) authBtn.innerText = "Закрыть";
            if (userLabel) {
                  userLabel.innerText = authToken
                        ? `👤 ${currentDisplayName || currentUsername}`
                        : "⏳ Вход через Telegram…";
            }
            return;
      }

      if (authToken && currentUsername) {
            hideModal(modal);
            if (userLabel) userLabel.innerText = `👤 ${currentDisplayName || currentUsername}`;
            if (authBtn) authBtn.innerText = "Выйти";
      } else {
            showModal(modal);
            if (userLabel) userLabel.innerText = "";
            if (authBtn) authBtn.innerText = "Войти";
      }
}

function toggleAuthMode() {
      isRegisterMode = !isRegisterMode;
      const title = document.getElementById("authModalTitle");
      const btnSubmit = document.getElementById("btnSubmitAuth");
      const btnToggle = document.getElementById("btnToggleAuthMode");

      if (title) title.innerText = isRegisterMode ? "Регистрация" : "Вход в аккаунт";
      if (btnSubmit) btnSubmit.innerText = isRegisterMode ? "Зарегистрироваться" : "Войти";
      if (btnToggle) btnToggle.innerText = isRegisterMode ? "Уже есть аккаунт? Войти" : "Создать новый аккаунт";
}

async function submitAuthForm() {
      const usernameInput = document.getElementById("authLogin");
      const passwordInput = document.getElementById("authPassword");

      const username = usernameInput ? usernameInput.value.trim() : "";
      const password = passwordInput ? passwordInput.value.trim() : "";

      if (!username || !password) return alert("Заполните логин и пароль!");

      try {
            let res;
            if (isRegisterMode) {
                  res = await fetch("/api/auth/register", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ username, password })
                  });
            } else {
                  const formData = new URLSearchParams();
                  formData.append("username", username);
                  formData.append("password", password);
                  res = await fetch("/api/auth/login", {
                        method: "POST",
                        headers: { "Content-Type": "application/x-www-form-urlencoded" },
                        body: formData
                  });
            }

            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Ошибка авторизации");

            authToken = data.access_token;
            currentUsername = data.username || username;
            currentDisplayName = data.display_name || currentUsername;
            sessionStorage.setItem("auth_token", authToken);
            sessionStorage.setItem("auth_user", currentUsername);
            sessionStorage.setItem("auth_display", currentDisplayName);

            checkAuthUI();
            loadSourcesList();
            updateDictBadgeCount();
      } catch (e) {
            alert(e.message);
      }
}

function logout() {
      authToken = null;
      currentUsername = null;
      currentDisplayName = null;
      sessionStorage.removeItem("auth_token");
      sessionStorage.removeItem("auth_user");
      sessionStorage.removeItem("auth_display");

      // Сбрасываем таблицы и счетчики
      const tbody = document.getElementById("vocabTableBody");
      if (tbody) tbody.innerHTML = "";

      const countEl = document.getElementById("dictCount");
      if (countEl) countEl.innerText = "0";

      const phrasesList = document.getElementById("phrasesList");
      if (phrasesList) phrasesList.innerHTML = "";

      const wordsList = document.getElementById("wordsList");
      if (wordsList) wordsList.innerHTML = "";

      checkAuthUI();

      // Перезагружаем страницу, чтобы полностью обнулить состояние в памяти
      window.location.reload();
}

function handleAuthButtonClick() {
      if (isTelegramMiniApp) {
            const tg = getTelegramWebApp();
            if (tg) tg.close();
            return;
      }
      if (authToken) {
            logout();
      } else {
            showModal(document.getElementById("authModal"));
      }
}


// ====================================================
// РИДЕР, ВЫДЕЛЕНИЕ И АНАЛИЗ
// ====================================================

let currentSelectedText = "";
let currentSelectedSentence = "";

function hideSelectionTooltip() {
      const tooltip = document.getElementById("selectionTooltip");
      if (tooltip) tooltip.style.display = "none";
}

function switchTab(tabId, btn) {
      hideSelectionTooltip();

      document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));

      const targetTab = document.getElementById(tabId);
      if (targetTab) targetTab.classList.add('active');
      if (btn) btn.classList.add('active');

      document.querySelectorAll('.bn-btn[data-tab]').forEach(el =>
            el.classList.toggle('active', el.dataset.tab === tabId));
      document.querySelectorAll('.nav-tabs .tab-btn').forEach(el => {
            const m = /switchTab\('([^']+)'/.exec(el.getAttribute('onclick') || '');
            el.classList.toggle('active', !!m && m[1] === tabId);
      });
}

function setReaderMode(mode) {
      hideSelectionTooltip();

      const inputArea = document.getElementById("inputText");
      const readModeContainer = document.getElementById("readModeContainer");
      const readArea = document.getElementById("readArea");
      const btnEdit = document.getElementById("btnModeEdit");
      const btnRead = document.getElementById("btnModeRead");

      const rawText = inputArea.value.trim();

      if (mode === 'read') {
            if (!rawText) {
                  alert("Сначала вставьте текст для чтения!");
                  return;
            }

            readArea.innerHTML = rawText
                  .split(/\n\s*\n/)
                  .map(p => `<p style="margin-bottom: 1.2em; line-height: 1.8;">${p.replace(/\n/g, "<br>")}</p>`)
                  .join("");

            inputArea.style.display = "none";
            if (readModeContainer) readModeContainer.style.display = "block";

            if (btnEdit) btnEdit.classList.remove("active");
            if (btnRead) btnRead.classList.add("active");
      } else {
            if (readModeContainer) readModeContainer.style.display = "none";
            inputArea.style.display = "block";

            if (btnRead) btnRead.classList.remove("active");
            if (btnEdit) btnEdit.classList.add("active");
      }
}

async function analyzeText() {
      const text = document.getElementById("inputText").value.trim();
      if (!text) return alert("Введите текст!");

      const lang = document.getElementById("readerLanguage") ? document.getElementById("readerLanguage").value : "es";

      try {
            const res = await apiFetch("/api/analyze", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                        text: text,
                        language: lang
                  })
            });
            const data = await res.json();
            renderList("phrasesList", data.phrases || [], "phrase");
            renderList("wordsList", data.rare_words || [], "word");
            updateDictBadgeCount();
      } catch (e) {
            console.error("Ошибка при анализе текста:", e);
            alert("Не удалось проанализировать текст.");
      }
}

function renderList(containerId, items, type) {
      const container = document.getElementById(containerId);
      if (!container) return;

      if (!items.length) {
            container.innerHTML = "<p style='color:var(--text-muted); font-style:italic;'>Ничего нового не найдено.</p>";
            return;
      }

      container.innerHTML = items.map(item => {
            let statusBadge = "";
            let cardClass = "card";

            const isTracked = item.dict_info !== null && item.dict_info !== undefined;
            const existingTrans = item.dict_info?.translation || "";
            const existingBreakdown = item.dict_info?.breakdown || "";

            const termValue = item.original || item.word || item.term || "";
            const lemmaValue = item.lemma || termValue;
            const sentenceValue = item.sentence || item.context || "";
            const safeId = escapeId(lemmaValue + "_" + termValue);

            if (isTracked) {
                  if (item.dict_info?.status === 'learning') {
                        cardClass += " in-dict-learning";
                        statusBadge = `<span class="tag tag-learning">В словаре (${item.dict_info?.seen_count || 1})</span>`;
                  } else {
                        cardClass += " in-dict-known";
                        statusBadge = `<span class="tag tag-known">✓ Выучено (${item.dict_info?.seen_count || 1})</span>`;
                  }
            } else {
                  statusBadge = `<span class="tag tag-gray">${type === 'phrase' ? 'Оборот' : (item.pos || item.lemma)}</span>`;
            }

            const hasResult = Boolean(existingTrans || existingBreakdown);

            return `
        <div class="${cardClass}" id="card-${safeId}">
            <div class="card-content">
                <div class="card-header">
                    <span class="word-title">${termValue.toUpperCase()}</span>
                    ${statusBadge}
                </div>
                <div class="context">"${sentenceValue}"</div>
                
                <div class="llm-result-box" id="box-${safeId}" style="${hasResult ? '' : 'display:none;'}">
                    <div class="translation-text" id="trans-${safeId}">${existingTrans ? '🇷🇺 ' + existingTrans : ''}</div>
                    <div class="breakdown-text" id="break-${safeId}" style="${existingBreakdown ? '' : 'display:none;'}">
                        ${existingBreakdown ? '🧩 <strong>Состав:</strong> ' + existingBreakdown : ''}
                    </div>
                </div>
            </div>
            <div class="btn-group">
                <button class="btn btn-translate" onclick="translateItem('${escapeJs(termValue)}', '${safeId}')">🔤 Перевод</button>
                <button class="btn btn-translate" onclick="explainItem('${escapeJs(termValue)}', '${escapeJs(lemmaValue)}', '${escapeJs(sentenceValue)}', '${safeId}', '${type}')">🌐 Разбор LLM</button>
                <button class="btn ${isTracked ? 'btn-known' : 'btn-learn'}" onclick="saveWord('${type}', '${escapeJs(termValue)}', '${escapeJs(lemmaValue)}', '${escapeJs(sentenceValue)}', 'learning', '${safeId}', this)">
                    ${isTracked ? 'В словарь (учу)' : '➕ В словарь'}
                </button>
                <button class="btn btn-known" onclick="saveWord('${type}', '${escapeJs(termValue)}', '${escapeJs(lemmaValue)}', '${escapeJs(sentenceValue)}', 'known', '${safeId}', this)">✓ Знаю</button>
            </div>
        </div>`;
      }).join("");
}

async function translateItem(text, safeId) {
      console.log("translateItem вызван для:", text, safeId);
      const boxDiv = document.getElementById("box-" + safeId);
      const transDiv = document.getElementById("trans-" + safeId);

      // Определяем язык (по умолчанию en)
      const langEl = document.getElementById("readerLanguage");
      const breakDiv = document.getElementById("break-" + safeId);
      const lang = langEl ? langEl.value : "en";

      if (boxDiv) {
            boxDiv.style.display = "flex";
      }
      if (transDiv) {
            transDiv.innerText = "⏳ Переводим...";
      }
      if (breakDiv) breakDiv.style.display = "none";

      try {
            const res = await apiFetch("/api/translate", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                        text: text,
                        from_lang: lang,
                        to_lang: "ru"
                  })
            });

            const data = await res.json();
            console.log("Ответ от сервера:", data);

            if (!res.ok) {
                  throw new Error(data.detail || `Ошибка ${res.status}`);
            }

            const translation = data.translated_text || "Перевод не найден";
            if (transDiv) {
                  transDiv.innerText = "🇷🇺 " + translation;
                  transDiv.dataset.translation = translation;
            }
      } catch (e) {
            console.error("Ошибка перевода:", e);
            if (transDiv) {
                  transDiv.innerText = "⚠️ Ошибка: " + e.message;
            }
      }
}

async function explainItem(term, lemma, sentence, safeId, itemType) {
      const boxDiv = document.getElementById("box-" + safeId);
      const transDiv = document.getElementById("trans-" + safeId);
      const breakDiv = document.getElementById("break-" + safeId);
      const lang = document.getElementById("readerLanguage") ? document.getElementById("readerLanguage").value : "es";

      if (boxDiv) boxDiv.style.display = "flex";
      if (transDiv) transDiv.innerText = "⏳ Разбираем...";
      if (breakDiv) breakDiv.style.display = "none";

      try {
            const res = await apiFetch("/api/explain", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                        text: term,
                        sentence: sentence || "",
                        lemma: lemma || term,
                        item_type: itemType || "word",
                        language: lang
                  })
            });
            const data = await res.json();

            const translation = data.translation || "Перевод не найден";
            if (transDiv) {
                  transDiv.innerText = "🇷🇺 " + translation;
                  transDiv.dataset.translation = translation;
            }

            if (data.breakdown && breakDiv) {
                  breakDiv.innerHTML = "🧩 <strong>Состав:</strong> " + data.breakdown;
                  breakDiv.dataset.breakdown = data.breakdown;
                  breakDiv.style.display = "block";
            }
      } catch (e) {
            if (transDiv) transDiv.innerText = "Ошибка разбора";
            console.error(e);
      }
}

async function saveWord(type, term, lemma, sentence, status, safeId, btnElement) {
      if (btnElement) {
            btnElement.disabled = true;
            btnElement.innerText = "⏳...";
      }

      const transDiv = document.getElementById("trans-" + safeId);
      const breakDiv = document.getElementById("break-" + safeId);
      const lang = document.getElementById("readerLanguage") ? document.getElementById("readerLanguage").value : "es";
      const source = getActiveReaderSource();
      localStorage.setItem("last_selected_source", source);

      const translation = transDiv ? (transDiv.dataset.translation || transDiv.innerText.replace('🇷🇺 ', '').replace('⏳ Разбираем...', '')) : "";
      const breakdown = breakDiv ? (breakDiv.dataset.breakdown || breakDiv.innerText.replace('🧩 Состав: ', '')) : "";

      try {
            await apiFetch("/api/vocab/save", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                        user_id: currentUsername,
                        item_type: type,
                        term: term,
                        lemma: lemma,
                        context_sentence: sentence,
                        status: status,
                        translation: translation,
                        breakdown: breakdown,
                        source: source,
                        language: lang
                  })
            });

            const card = document.getElementById("card-" + safeId);
            if (card) {
                  card.classList.toggle('in-dict-known', status === 'known');
                  card.classList.toggle('in-dict-learning', status === 'learning');
            }

            if (btnElement) {
                  btnElement.disabled = false;
                  btnElement.innerText = status === 'known' ? "✓ Выучено" : "✓ В словаре!";
            }
            updateDictBadgeCount();
      } catch (e) {
            console.error(e);
            if (btnElement) btnElement.disabled = false;
      }
}

async function handleManualSelection() {
      hideSelectionTooltip();

      const term = currentSelectedText;
      const sentence = currentSelectedSentence;
      if (!term) return;

      const isPhrase = term.includes(" ");
      const itemType = isPhrase ? "phrase" : "word";

      const manualSection = document.getElementById("manualSection");
      if (manualSection) manualSection.style.display = "block";

      const container = document.getElementById("manualList");
      if (!container) return;

      const safeId = escapeId("manual_" + term + "_" + Date.now());

      // Создаем DOM-элемент карточки
      const card = document.createElement("div");
      card.className = "card";
      card.id = `card-${safeId}`;
      card.style.borderLeft = "4px solid var(--primary)";

      card.innerHTML = `
        <div class="card-content">
            <div class="card-header">
                <span class="word-title"></span>
                <span class="tag tag-gray">${isPhrase ? 'Фраза (выбор)' : 'Слово (выбор)'}</span>
            </div>
            <div class="context"></div>
            
            <div class="llm-result-box" id="box-${safeId}" style="display: flex;">
                <div class="translation-text" id="trans-${safeId}">⏳ Выберите действие...</div>
                <div class="breakdown-text" id="break-${safeId}" style="display:none;"></div>
            </div>
        </div>
        <div class="btn-group">
            <button class="btn btn-translate" id="btn-trans-${safeId}">🔤 Перевод</button>
            <button class="btn btn-translate" id="btn-llm-${safeId}">🌐 Разбор LLM</button>
            <button class="btn btn-learn" id="btn-save-learn-${safeId}">➕ В словарь</button>
            <button class="btn btn-known" id="btn-save-known-${safeId}">✓ Знаю</button>
        </div>
      `;

      // Безопасно вставляем текст (защита от сломанных кавычек и XSS)
      card.querySelector(".word-title").textContent = term.toUpperCase();
      card.querySelector(".context").textContent = `"${sentence}"`;

      // Добавляем карточку в начало списка
      container.prepend(card);

      // Привязываем обработчики событий напрямую к кнопкам
      document.getElementById(`btn-trans-${safeId}`).addEventListener("click", () => {
            translateItem(term, safeId);
      });

      document.getElementById(`btn-llm-${safeId}`).addEventListener("click", () => {
            explainItem(term, term, sentence, safeId, itemType);
      });

      const btnLearn = document.getElementById(`btn-save-learn-${safeId}`);
      btnLearn.addEventListener("click", () => {
            saveWord(itemType, term, term, sentence, 'learning', safeId, btnLearn);
      });

      const btnKnown = document.getElementById(`btn-save-known-${safeId}`);
      btnKnown.addEventListener("click", () => {
            saveWord(itemType, term, term, sentence, 'known', safeId, btnKnown);
      });
}

// ====================================================
// ОБРАБОТКА ВЫДЕЛЕНИЯ ТЕКСТА (DESKTOP + iOS / SAFARI)
// ====================================================

let selectionTimeout = null;
let lastPointer = null;
["mouseup", "touchend"].forEach(ev => document.addEventListener(ev, (e) => {
      const t = (e.changedTouches && e.changedTouches[0]) || e;
      lastPointer = { x: t.clientX, y: t.clientY };
}, true));
(function () {
      const ta = document.getElementById("inputText");
      if (!ta) return;
      ["select", "keyup"].forEach(ev => ta.addEventListener(ev, () => setTimeout(checkAndShowSelectionTooltip, 50)));
})();

function hideSelectionTooltip() {
      const tooltip = document.getElementById("selectionTooltip");
      if (tooltip) {
            tooltip.style.display = "none";
      }
}

function checkAndShowSelectionTooltip() {
      const readArea = document.getElementById("readArea");
      const tooltip = document.getElementById("selectionTooltip");
      const ta = document.getElementById("inputText");
      if (tooltip && ta && ta.style.display !== "none" && document.activeElement === ta) {
            const st = ta.selectionStart, en = ta.selectionEnd;
            const txt = ta.value.slice(st, en).trim();
            if (en > st && txt.length >= 2 && txt.length <= 3000) {
                  currentSelectedText = txt;
                  const v = ta.value;
                  const s0 = Math.max(v.lastIndexOf(".", st - 1), v.lastIndexOf("!", st - 1), v.lastIndexOf("?", st - 1), v.lastIndexOf("\n", st - 1)) + 1;
                  const m = v.slice(en).search(/[.!?\n]/);
                  const e0 = m === -1 ? v.length : en + m + 1;
                  currentSelectedSentence = v.slice(s0, e0).trim() || txt;
                  const r = ta.getBoundingClientRect();
                  const py = (lastPointer && lastPointer.y) || (r.top + 40);
                  const px = (lastPointer && lastPointer.x) || (r.left + r.width / 2);
                  tooltip.style.display = "block";
                  const w = tooltip.offsetWidth || 150;
                  tooltip.style.top = `${Math.max(10, window.pageYOffset + py - 56)}px`;
                  tooltip.style.left = `${Math.max(10, Math.min(window.pageXOffset + px - w / 2, window.innerWidth - w - 10))}px`;
            } else {
                  hideSelectionTooltip();
            }
            return;
      }
      if (!tooltip || !readArea || readArea.style.display === "none") {
            hideSelectionTooltip();
            return;
      }

      const selection = window.getSelection();
      if (!selection || selection.rangeCount === 0 || selection.isCollapsed) {
            hideSelectionTooltip();
            return;
      }

      const text = selection.toString().trim();

      // Проверяем, что выделение пересекает контейнер чтения
      const range = selection.getRangeAt(0);
      const isInsideReadArea = readArea.contains(range.commonAncestorContainer) ||
            readArea.contains(selection.anchorNode) ||
            readArea.contains(selection.focusNode);

      if (!isInsideReadArea) {
            hideSelectionTooltip();
            return;
      }

      if (text.length >= 2 && text.length <= 3000) {
            currentSelectedText = text;
            currentSelectedSentence = extractSurroundingSentence(selection, text);

            try {
                  const rect = range.getBoundingClientRect();
                  if (rect.width === 0 && rect.height === 0) return;

                  tooltip.style.display = "block";

                  // Расчет позиции с учетом прокрутки страницы
                  const topPos = window.pageYOffset + rect.top - 48;
                  let leftPos = window.pageXOffset + rect.left + (rect.width / 2) - (tooltip.offsetWidth || 150) / 2;

                  // Ограничители по краям экрана
                  leftPos = Math.max(10, Math.min(leftPos, window.innerWidth - 170));

                  tooltip.style.top = `${Math.max(10, topPos)}px`;
                  tooltip.style.left = `${leftPos}px`;
            } catch (e) {
                  console.error("Ошибка позиционирования тултипа:", e);
            }
      } else {
            hideSelectionTooltip();
      }
}

// 1. Отслеживание изменения диапазона (iOS и смещение маркеров)
document.addEventListener("selectionchange", () => {
      clearTimeout(selectionTimeout);
      selectionTimeout = setTimeout(() => {
            checkAndShowSelectionTooltip();
      }, 150);
});

// 2. Отпускание мыши / пальца
document.addEventListener("mouseup", () => {
      setTimeout(checkAndShowSelectionTooltip, 30);
});

document.addEventListener("touchend", () => {
      setTimeout(checkAndShowSelectionTooltip, 100);
});

// 3. Закрытие тултипа: закрываем ТОЛЬКО если клик произошел мимо тултипа И мимо зоны чтения
document.addEventListener("mousedown", (e) => {
      const tooltip = document.getElementById("selectionTooltip");
      const readArea = document.getElementById("readArea");

      // Если кликнули внутрь тултипа — не сбрасываем выделение
      if (tooltip && tooltip.contains(e.target)) {
            e.preventDefault(); // Не дает браузеру сбросить selection до выполнения click
            return;
      }

      // Если кликнули вне зоны чтения — прячем тултип
      if (readArea && !readArea.contains(e.target)) {
            hideSelectionTooltip();
      }
});

function extractSurroundingSentence(selection, term) {
      try {
            const anchorNode = selection.anchorNode;
            if (!anchorNode) return term;
            const fullNodeText = anchorNode.textContent || "";
            const sentences = fullNodeText.match(/[^.!?\n]+[.!?]?/g) || [fullNodeText];
            const matchedSentence = sentences.find(s => s.includes(term));
            return (matchedSentence ? matchedSentence.trim() : term);
      } catch {
            return term;
      }
}

// ====================================================
// СЛОВАРЬ И ПАГИНАЦИЯ
// ====================================================

let currentOffset = 0;
const PAGE_SIZE = 20;
let currentItems = [];
let totalMatchingItems = 0;
let debounceTimer = null;

async function loadVocabulary(reset = true) {
      if (!authToken || !currentUsername) return;

      if (reset) {
            currentOffset = 0;
            currentItems = [];
      }

      const lang = document.getElementById("filterLanguage") ? document.getElementById("filterLanguage").value : "all";
      const source = document.getElementById("filterSource") ? document.getElementById("filterSource").value : "all";
      const search = document.getElementById("filterInput") ? document.getElementById("filterInput").value.trim() : "";

      // Запрос идет на /api/vocab, а пользователя бэкенд узнает сам по JWT токену
      let url = `/api/vocab?limit=${PAGE_SIZE}&offset=${currentOffset}`;
      url += `&language=${encodeURIComponent(lang)}`;
      if (source !== "all") url += `&source=${encodeURIComponent(source)}`;
      if (search) url += `&search=${encodeURIComponent(search)}`;

      try {
            const res = await apiFetch(url);
            const data = await res.json();

            totalMatchingItems = data.total || 0;
            const dictCountEl = document.getElementById("dictCount");
            if (dictCountEl) dictCountEl.innerText = totalMatchingItems;

            if (reset) {
                  currentItems = data.items || [];
            } else {
                  currentItems = [...currentItems, ...(data.items || [])];
            }

            renderVocabTable(currentItems);
            updatePaginationControls(data.has_more);
      } catch (e) {
            console.error("Ошибка загрузки словаря:", e);
      }
}

function handleFilterChange() {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
            loadVocabulary(true);
      }, 250);
}

function loadNextPage() {
      currentOffset += PAGE_SIZE;
      loadVocabulary(false);
}

function updatePaginationControls(hasMore) {
      const container = document.getElementById("loadMoreContainer");
      const countInfo = document.getElementById("loadedCountInfo");

      if (!container || !countInfo) return;

      if (hasMore) {
            container.style.display = "block";
            countInfo.innerText = `${currentItems.length} из ${totalMatchingItems}`;
      } else {
            container.style.display = "none";
      }
}

function updateSourceDropdown(sources) {
      const select = document.getElementById("filterSource");
      if (!select) return;
      const currentSelected = select.value;

      let html = '<option value="all">📚 Все источники</option>';
      sources.forEach(src => {
            const isSelected = (src === currentSelected) ? 'selected' : '';
            html += `<option value="${src}" ${isSelected}>${src}</option>`;
      });
      select.innerHTML = html;
}

function renderVocabTable(items) {
      const tbody = document.getElementById("vocabTableBody");
      if (!tbody) return;

      if (!items.length) {
            tbody.innerHTML = "<tr><td colspan='8' style='text-align:center; color:var(--text-muted); padding:20px;'>Ничего не найдено</td></tr>";
            return;
      }

      tbody.innerHTML = items.map(item => {
            const contextsHtml = (item.contexts || []).slice(0, 3).map(c => `<li>"${c}"</li>`).join("");
            const langBadge = item.language === 'en' ? '🇬🇧 EN' : '🇪🇸 ES';

            const curSrc = item.source && item.source !== "Общее" ? item.source : "";
            const srcs = Array.from(new Set([...(window._readerSources || []), curSrc].filter(Boolean)));
            const srcOpts = (curSrc ? "" : `<option value="Общее" selected>Общее</option>`) + srcs.map(x => `<option value="${escHtml(x)}" ${x === curSrc ? "selected" : ""}>${escHtml(x)}</option>`).join("");

            return `
        <tr id="row-${item.id}" class="${window._openVocab && window._openVocab.has(item.id) ? 'open' : ''}" onclick="toggleVocabCard(event, ${item.id})">
            <td class="vc-lang"><strong>${langBadge}</strong></td>
            <td class="vc-type"><span class="tag ${item.item_type === 'phrase' ? 'tag-learning' : 'tag-gray'}">${item.item_type === 'phrase' ? 'Оборот' : 'Слово'}</span></td>
            <td class="vocab-word-block">
                <strong>${item.lemma}</strong>${String(item.term||"").trim().toLowerCase() !== String(item.lemma||"").trim().toLowerCase() ? ` <small>(${item.term})</small>` : ""}
                <div style="font-size: 11px; color: var(--text-muted); margin-top:2px;">📖 <em>${item.source && item.source !== 'Общее' ? escHtml(item.source) : 'Общее'}</em></div>
                ${item.translation ? `<div class="vocab-translation">🇷🇺 ${item.translation}</div>` : ''}
                ${item.breakdown ? `<div class="vocab-breakdown">🧩 ${item.breakdown}</div>` : ''}
            </td>
            <td class="vc-ctx"><ol class="context-list">${contextsHtml}</ol></td>
            <td class="vc-status">
                <select onchange="updateStatus(${item.id}, this.value)" style="padding:4px 6px; font-size:12px;">
                    <option value="learning" ${item.status === 'learning' ? 'selected' : ''}>🟡 Учу</option>
                    <option value="known" ${item.status === 'known' ? 'selected' : ''}>🟢 Знаю</option>
                </select>
            </td>
            <td class="vc-src"><select class="vc-src-select" onchange="updateItemSource(${item.id}, this.value)">${srcOpts}</select></td>
            <td class="vc-del"><button class="btn btn-del" onclick="deleteItem(${item.id})">✕</button></td>
        </tr>`;
      }).join("");
}

function toggleVocabCard(e, id) {
      if (e.target.closest('select, button, option')) return;
      if (!window.matchMedia('(max-width:768px)').matches) return;
      window._openVocab = window._openVocab || new Set();
      const row = document.getElementById('row-' + id);
      if (window._openVocab.has(id)) { window._openVocab.delete(id); row.classList.remove('open'); }
      else { window._openVocab.add(id); row.classList.add('open'); }
}

async function updateStatus(id, newStatus) {
      await apiFetch(`/api/vocab/${id}/status?status=${newStatus}`, { method: "PATCH" });
      const item = currentItems.find(i => i.id === id);
      if (item) item.status = newStatus;
}

async function updateItemSource(id, src) {
      const r = await apiFetch(`/api/vocab/${id}/source?source=${encodeURIComponent(src)}`, { method: "PATCH" });
      if (!r.ok) return;
      const item = currentItems.find(i => i.id === id);
      if (item) item.source = src;
      renderVocabTable(currentItems);
}

async function deleteItem(id) {
      if (!confirm("Удалить из словаря?")) return;
      await apiFetch(`/api/vocab/${id}`, { method: "DELETE" });
      currentItems = currentItems.filter(i => i.id !== id);
      renderVocabTable(currentItems);
      updateDictBadgeCount();
}

async function updateDictBadgeCount() {
      if (!authToken || !currentUsername) return;
      try {
            const res = await apiFetch(`/api/vocab?limit=1&offset=0`);
            const data = await res.json();
            const dictCountEl = document.getElementById("dictCount");
            if (dictCountEl) {
                  dictCountEl.innerText = data.total !== undefined ? data.total : 0;
            }
      } catch (e) {
            console.error(e);
      }
}

// Единая функция обновления обоих селекторов (в ридере и в словаре)
function populateAllSourceDropdowns(sources = []) {
      const readerSelect = document.getElementById("readerSourceSelect");
      const filterSelect = document.getElementById("filterSource");

      const savedReaderSource = localStorage.getItem("last_selected_source") || "Общее";
      const currentFilterSource = filterSelect ? filterSelect.value : "all";

      // Убираем дубли и гарантируем наличие 'Общее'
      const uniqueSources = Array.from(new Set(sources.filter(Boolean)));
      const realSources = uniqueSources.filter(x => x !== "Общее");

      // 1. Обновляем селект в ридере
      if (readerSelect) {
            readerSelect.value = realSources.includes(savedReaderSource) ? savedReaderSource : (realSources[0] || "Общее");
            window._readerSources = realSources;
            renderSourceMenu();
      }

      // 2. Обновляем селект в словаре
      if (filterSelect) {
            let filterHtml = '<option value="all">📚 Все источники</option>';
            realSources.forEach(src => {
                  const isSelected = (src === currentFilterSource) ? 'selected' : '';
                  filterHtml += `<option value="${src}" ${isSelected}>${src}</option>`;
            });
            filterSelect.innerHTML = filterHtml;
      }
}

// Загрузка источников с бэкенда
async function loadSourcesList() {
      if (!authToken || !currentUsername) return;
      try {
            const res = await apiFetch("/api/sources");
            if (!res.ok) return;
            const data = await res.json();
            const sources = data.sources || [];
            populateAllSourceDropdowns(sources);
      } catch (e) {
            console.error("Ошибка загрузки источников:", e);
      }
}

function getActiveReaderSource() {
      const input = document.getElementById("readerSourceInput");
      if (input && input.style.display !== "none" && input.value.trim()) {
            return input.value.trim();
      }
      const sel = document.getElementById("readerSourceSelect");
      return sel && sel.value ? sel.value : "Общее";
}

function renderSourceMenu() {
      const menu = document.getElementById("srcMenu");
      if (!menu) return;
      const cur = document.getElementById("readerSourceSelect").value || "Общее";
      const list = (window._readerSources || []).filter(x => x !== "Общее");
      const check = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5 9-10"/></svg>';
      menu.innerHTML = list.map(src =>
            `<div class="src-opt${src === cur ? " sel" : ""}" data-src="${escHtml(src)}"><span>${src === "Общее" ? "Без источника" : escHtml(src)}</span>${src === cur ? check : ""}</div>`
      ).join("") + '<div class="src-sep"></div><div class="src-opt src-new" data-new="1">+ Новый источник</div>';
      menu.querySelectorAll(".src-opt").forEach(el => {
            el.onclick = (ev) => {
                  ev.stopPropagation();
                  if (el.dataset.new) startNewSource();
                  else selectReaderSource(el.dataset.src);
            };
      });
      document.getElementById("srcTriggerLabel").textContent = cur === "Общее" ? "Без источника" : cur;
}

function selectReaderSource(val) {
      document.getElementById("readerSourceSelect").value = val;
      localStorage.setItem("last_selected_source", val);
      closeSourceMenu();
      renderSourceMenu();
}

function toggleSourceMenu(e) {
      if (e) e.stopPropagation();
      const m = document.getElementById("srcMenu");
      m.style.display = m.style.display === "none" ? "block" : "none";
      if (m.style.display === "block") {
            const pop = document.getElementById("userPop");
            if (pop) pop.hidden = true;
      }
}

function closeSourceMenu() {
      const m = document.getElementById("srcMenu");
      if (m) m.style.display = "none";
}

document.addEventListener("click", (e) => {
      const p = document.getElementById("srcPicker");
      if (p && !p.contains(e.target)) closeSourceMenu();
});

function startNewSource() {
      closeSourceMenu();
      const input = document.getElementById("readerSourceInput");
      const trigger = document.getElementById("srcTrigger");
      input.value = "";
      input.style.display = "inline-block";
      trigger.style.display = "none";
      input.focus();
      const finish = (commit) => {
            const val = input.value.trim();
            input.style.display = "none";
            trigger.style.display = "";
            input.onkeydown = null;
            input.onblur = null;
            input.value = "";
            if (commit && val) {
                  const list = window._readerSources || ["Общее"];
                  const found = list.find(s => s.toLowerCase() === val.toLowerCase());
                  if (!found) {
                        list.push(val);
                        window._readerSources = list;
                  }
                  selectReaderSource(found || val);
            }
      };
      input.onkeydown = (ev) => {
            if (ev.key === "Enter") { ev.preventDefault(); input.onblur = null; finish(true); }
            else if (ev.key === "Escape") { input.onblur = null; finish(false); }
      };
      input.onblur = () => finish(true);
}

function onLanguageChange() {
      const val = document.getElementById("readerLanguage").value;
      localStorage.setItem("last_selected_lang", val);
}

function escapeJs(str) {
      if (!str) return '';
      return String(str)
            .replace(/\\/g, '\\\\')
            .replace(/'/g, "\\x27")
            .replace(/"/g, '&quot;')
            .replace(/\n/g, ' ');
}
function escapeId(str) { return encodeURIComponent(str).replace(/%/g, '_'); }


// ====================================================
// ЕДИНАЯ ТОЧКА СТАРТА ПРИЛОЖЕНИЯ
// ====================================================

document.addEventListener("DOMContentLoaded", async () => {
      isTelegramMiniApp = detectTelegramMiniApp();
      if (isTelegramMiniApp) {
            document.body.classList.add("telegram-mini-app");
            applyTelegramChrome();
            try {
                  await loginWithTelegram();
            } catch (e) {
                  alert(e.message || "Ошибка входа через Telegram");
            }
      }

      checkAuthUI();

      const savedLang = localStorage.getItem("last_selected_lang");
      if (savedLang) {
            const langEl = document.getElementById("readerLanguage");
            if (langEl) langEl.value = savedLang;
      }

      if (authToken && currentUsername) {
            loadSourcesList();
            updateDictBadgeCount();
      }
});


// auth modal
function openAuthModal() {
      showModal(document.getElementById("authModal"));
}

function closeAuthModal() {
      hideModal(document.getElementById("authModal"));
}

// modals: Gemini key / Lara Translate

function closeUserPop() {
      const pop = document.getElementById("userPop");
      if (pop) pop.hidden = true;
}

function openGeminiModal() {
      closeUserPop();
      document.getElementById("inputApiKey").value = "";
      showModal(document.getElementById("geminiModal"));
      document.getElementById("inputApiKey").focus();
}

function closeGeminiModal() {
      hideModal(document.getElementById("geminiModal"));
      document.getElementById("inputApiKey").value = "";
}

async function openLaraModal() {
      closeUserPop();
      document.getElementById("inputLaraId").value = "";
      document.getElementById("inputLaraSecret").value = "";
      const status = document.getElementById("laraStatus");
      status.innerText = "";
      showModal(document.getElementById("laraModal"));
      document.getElementById("inputLaraId").focus();
      try {
            const res = await apiFetch("/api/auth/lara");
            if (res.ok) {
                  const d = await res.json();
                  status.innerText = d.configured ? "✅ Lara подключена" : "Lara не настроена (используется Argos)";
            refreshKeyStatuses();
            }
      } catch (e) { /* статус необязателен */ }
}

function closeLaraModal() {
      hideModal(document.getElementById("laraModal"));
      document.getElementById("inputLaraId").value = "";
      document.getElementById("inputLaraSecret").value = "";
}

async function postSetting(url, body) {
      const res = await apiFetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body)
      });
      if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || "Ошибка сохранения");
      }
      return res.json();
}

async function saveGemini() {
      const key = document.getElementById("inputApiKey").value.trim();
      if (!key) return alert("Нечего сохранять");
      try {
            await postSetting("/api/auth/api-key", { api_key: key });
            alert("Ключ сохранён");
            closeGeminiModal();
            refreshKeyStatuses();
      } catch (e) {
            alert(e.message);
      }
}

async function saveLara() {
      const laraId = document.getElementById("inputLaraId").value.trim();
      const laraSecret = document.getElementById("inputLaraSecret").value.trim();
      if (!laraId && !laraSecret) return alert("Нечего сохранять");
      try {
            await postSetting("/api/auth/lara", { access_key_id: laraId, access_key_secret: laraSecret });
            alert("Lara сохранена");
            closeLaraModal();
            refreshKeyStatuses();
      } catch (e) {
            alert(e.message);
      }
}

async function deleteLara() {
      try {
            const res = await apiFetch("/api/auth/lara", { method: "DELETE" });
            if (!res.ok) throw new Error("Не удалось удалить");
            document.getElementById("laraStatus").innerText = "Lara не настроена (используется Argos)";
      } catch (e) {
            alert(e.message);
      }
}

// ===== Вкладка «Источники» (мобильная) =====
const DEFAULT_SOURCE = "Общее";
const LANG_NAMES = { es: "Испанский", en: "Английский" };

function escHtml(t) {
      return String(t).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

async function loadSourcesTab() {
      const box = document.getElementById("sourcesList");
      if (!box || !authToken) return;
      try {
            const res = await apiFetch("/api/sources/details");
            if (!res.ok) return;
            const data = await res.json();
            box.innerHTML = "";
            (data.sources || []).filter(s => s.name !== DEFAULT_SOURCE).forEach(src => {
                  const isDefault = src.name === DEFAULT_SOURCE;
                  const card = document.createElement("div");
                  card.className = "src-card";
                  const lang = !isDefault && src.language ? (LANG_NAMES[src.language] || src.language) : "";
                  card.innerHTML = `
                        <div class="src-row">
                              <div><div class="src-title">${isDefault ? "Без источника" : escHtml(src.name)}</div>
                              ${lang ? `<div class="src-lang">${escHtml(lang)}</div>` : ""}</div>
                              <div class="src-count">Слов: ${src.words}</div>
                        </div>
                        <div class="src-edit">
                              ${isDefault ? "" : `<input type="text" class="src-name" value="${escHtml(src.name)}">`}
                              <div class="src-actions">
                                    <button class="src-open">Открыть слова</button>
                                    ${isDefault ? "" : `<button class="src-del">Удалить источник</button>`}
                              </div>
                              ${isDefault ? "" : `<div class="src-note">При удалении слова останутся в словаре без источника.</div>`}
                        </div>`;
                  card.addEventListener("click", e => {
                        if (e.target.closest(".src-edit")) return;
                        const wasOpen = card.classList.contains("open");
                        box.querySelectorAll(".src-card.open").forEach(c => c.classList.remove("open"));
                        if (!wasOpen) card.classList.add("open");
                  });
                  card.querySelector(".src-open").onclick = () => openSourceWords(src.name);
                  const del = card.querySelector(".src-del");
                  if (del) del.onclick = () => deleteSource(src.name);
                  const inp = card.querySelector(".src-name");
                  if (inp) {
                        const commit = () => renameSource(src.name, inp.value, inp);
                        inp.addEventListener("change", commit);
                        inp.addEventListener("keydown", e => { if (e.key === "Enter") inp.blur(); });
                  }
                  box.appendChild(card);
            });
      } catch (e) {
            console.error("Ошибка загрузки источников:", e);
      }
}

async function sourceRequest(url, method, body) {
      const res = await apiFetch(url, {
            method,
            headers: body ? { "Content-Type": "application/json" } : undefined,
            body: body ? JSON.stringify(body) : undefined,
      });
      if (!res.ok) {
            let msg = "Ошибка";
            try { msg = (await res.json()).detail || msg; } catch (e) {}
            alert(msg);
            return false;
      }
      return true;
}

async function renameSource(oldName, newName, inp) {
      newName = newName.trim();
      if (!newName || newName === oldName) { if (inp) inp.value = oldName; return; }
      if (await sourceRequest("/api/sources/" + encodeURIComponent(oldName), "PATCH", { name: newName })) {
            await loadSourcesTab();
            loadSourcesList();
      } else if (inp) inp.value = oldName;
}

async function deleteSource(name) {
      if (!confirm(`Удалить источник «${name}»? Слова останутся в словаре без источника.`)) return;
      if (await sourceRequest("/api/sources/" + encodeURIComponent(name), "DELETE")) {
            await loadSourcesTab();
            loadSourcesList();
      }
}

function createSource() {
      const langSel = document.getElementById("readerLanguage");
      document.getElementById("newSourceName").value = "";
      document.getElementById("newSourceLang").value = langSel ? langSel.value : "es";
      showModal(document.getElementById("sourceModal"));
      document.getElementById("newSourceName").focus();
}

function closeSourceModal() {
      hideModal(document.getElementById("sourceModal"));
}

async function submitNewSource() {
      const name = document.getElementById("newSourceName").value.trim();
      if (!name) return;
      const language = document.getElementById("newSourceLang").value;
      if (await sourceRequest("/api/sources", "POST", { name, language })) {
            closeSourceModal();
            await loadSourcesTab();
            loadSourcesList();
      }
}

function openSourceWords(name) {
      switchTab("tab-vocab");
      const lang = document.getElementById("filterLanguage");
      if (lang) lang.value = "all";
      const sel = document.getElementById("filterSource");
      if (sel) {
            if (![...sel.options].some(o => o.value === name)) sel.add(new Option(name, name));
            sel.value = name;
      }
      loadVocabulary(true);
}
