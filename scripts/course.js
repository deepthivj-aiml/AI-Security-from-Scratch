const storage = {
  read(key) {
    try {
      return localStorage.getItem(key);
    } catch (error) {
      showStorageWarning(error);
      return null;
    }
  },
  write(key, value) {
    try {
      localStorage.setItem(key, value);
    } catch (error) {
      showStorageWarning(error);
    }
  },
};

function showStorageWarning(error) {
  console.warn("Could not access saved course settings:", error);
  const warning = document.querySelector("#storage-warning");
  if (warning) warning.textContent = "Browser storage is unavailable or unreadable. Progress may not survive a reload.";
}

const theme = document.querySelector("#theme");
function displayTheme(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  theme.setAttribute("aria-pressed", String(dark));
  theme.textContent = dark ? "Light mode" : "Dark mode";
}
const savedTheme = storage.read("ai-security:theme");
displayTheme(savedTheme ? savedTheme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
theme.addEventListener("click", () => {
  const dark = document.documentElement.dataset.theme !== "dark";
  displayTheme(dark);
  storage.write("ai-security:theme", dark ? "dark" : "light");
});

const lesson = document.querySelector("[data-lesson]");
if (lesson) {
  const key = `ai-security:progress:${lesson.dataset.lesson}`;
  const checkpoints = [...lesson.querySelectorAll(".checkpoints input")];
  const progress = lesson.querySelector("#progress");
  const quiz = lesson.querySelector("#quiz");
  const questions = [...quiz.querySelectorAll("fieldset")];
  const feedback = quiz.querySelector("#quiz-feedback");
  let state = { checkpoints: [], passed: false };
  try {
    const saved = JSON.parse(storage.read(key));
    if (saved) {
      if (!Array.isArray(saved.checkpoints) || typeof saved.passed !== "boolean") {
        throw new TypeError("Invalid lesson progress");
      }
      state = saved;
    }
  } catch (error) {
    showStorageWarning(error);
  }
  for (const checkbox of checkpoints) checkbox.checked = state.checkpoints.includes(checkbox.name);

  function showProgress() {
    const count = checkpoints.filter((checkbox) => checkbox.checked).length;
    progress.textContent = `${count} of ${checkpoints.length} checkpoints · ${state.passed ? "Quiz passed" : "Quiz not yet passed"}`;
  }

  showProgress();
  lesson.querySelector(".checkpoints").addEventListener("change", () => {
    state.checkpoints = checkpoints.filter((checkbox) => checkbox.checked).map((checkbox) => checkbox.name);
    storage.write(key, JSON.stringify(state));
    showProgress();
  });
  quiz.addEventListener("submit", (event) => {
    event.preventDefault();
    const score = questions.filter(
      (question) => question.querySelector("input:checked")?.value === question.dataset.answer,
    ).length;
    const passed = score === questions.length;
    feedback.textContent = `${score}/${questions.length} correct. ${passed ? "Quiz passed." : "Review the lesson and try again."}`;
    if (passed) {
      state.passed = true;
      storage.write(key, JSON.stringify(state));
      showProgress();
    }
  });
  const toc = lesson.querySelector(".toc");
  toc.addEventListener("click", (event) => {
    if (event.target.closest("a")) toc.open = false;
  });
}

const challenge = document.querySelector("#challenge-form");
if (challenge) {
  const key = "ai-security:challenge:phase03-capability-boundary";
  const feedback = document.querySelector("#challenge-feedback");
  const badge = document.querySelector("#challenge-badge");
  const input = challenge.querySelector("#challenge-flag");
  if (storage.read(key) === "solved") badge.hidden = false;
  challenge.addEventListener("submit", (event) => {
    event.preventDefault();
    if (input.value.trim() !== challenge.dataset.flag) {
      feedback.textContent = "Not quite. Revisit the lesson's capability boundary and try again.";
      return;
    }
    storage.write(key, "solved");
    feedback.textContent = "Correct. The model proposes; application policy grants authority.";
    badge.hidden = false;
  });
}

const query = document.querySelector("#catalog-query");
if (query) {
  const status = document.querySelector("#catalog-status");
  const phases = [...document.querySelectorAll(".phase")];
  let expanded;

  function expandLinkedPhase() {
    const phase = phases.find((item) => `#${item.id}` === location.hash);
    if (phase) phase.open = true;
  }

  function filterCatalog() {
    const terms = query.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const searching = terms.length > 0;
    if (searching && !expanded) expanded = phases.map((phase) => phase.open);
    let matches = 0;
    phases.forEach((phase, index) => {
      const heading = phase.querySelector("summary").firstElementChild.textContent.toLowerCase();
      const rows = [...phase.querySelectorAll(".lesson-row")];
      for (const row of rows) {
        const text = `${heading} ${row.textContent.toLowerCase()}`;
        row.hidden = !terms.every((term) => text.includes(term));
        if (!row.hidden) matches += 1;
      }
      phase.hidden = searching && !rows.some((row) => !row.hidden) && !terms.every((term) => heading.includes(term));
      if (searching) phase.open = !phase.hidden;
      else if (expanded) phase.open = expanded[index];
    });
    if (!searching) expanded = undefined;
    status.textContent = searching ? `${matches} matching ${matches === 1 ? "lesson" : "lessons"}` : "";
  }

  expandLinkedPhase();
  filterCatalog();
  window.addEventListener("hashchange", expandLinkedPhase);
  query.addEventListener("input", filterCatalog);
}

for (const link of document.querySelectorAll("[data-lesson-link]")) {
  try {
    const state = JSON.parse(storage.read(`ai-security:progress:${link.dataset.lessonLink}`));
    if (state?.passed) link.insertAdjacentText("beforeend", " — Quiz passed");
  } catch (error) {
    showStorageWarning(error);
  }
}

for (const pre of document.querySelectorAll("pre")) {
  const previous = pre.previousElementSibling;
  const afterCommand = previous && previous.querySelector('.code-head span[data-lang="terminal"]');
  const lang = (pre.dataset.lang === "text" && afterCommand) ? "output" : (pre.dataset.lang || "text");
  const block = document.createElement("div");
  block.className = "code-block";
  if (lang === "output") block.classList.add("output");
  const head = document.createElement("div");
  head.className = "code-head";
  const label = document.createElement("span");
  label.dataset.lang = lang;
  label.textContent = lang === "output" ? "Expected output" : lang;
  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "Copy";
  copy.setAttribute("aria-label", `Copy ${label.textContent} code`);
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(pre.innerText.replace(/\n$/, ""));
      copy.textContent = "Copied";
      copy.classList.add("copied");
    } catch {
      getSelection().selectAllChildren(pre);
      copy.textContent = "Press Ctrl+C";
    }
    setTimeout(() => { copy.textContent = "Copy"; copy.classList.remove("copied"); }, 1600);
  });
  head.append(label, copy);
  pre.replaceWith(block);
  block.append(head, pre);
}
