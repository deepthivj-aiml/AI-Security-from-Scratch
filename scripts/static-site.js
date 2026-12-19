async function showStaticScenario(route, scenario) {
  const base = document.documentElement.dataset.siteBase;
  try {
    const response = await fetch(`${base}/playgrounds.json`);
    if (!response.ok) throw new Error(`Scenario data request failed (${response.status})`);
    const playgrounds = await response.json();
    const normalizedRoute = route.endsWith("/") ? route.slice(0, -1) : route;
    const html = playgrounds[normalizedRoute]?.[scenario];
    if (!html) throw new Error("Unknown fixed scenario");
    const parsed = new DOMParser().parseFromString(html, "text/html");
    document.querySelector("#playground").replaceWith(parsed.body.firstElementChild);
    history.replaceState(null, "", `${location.pathname}?scenario=${encodeURIComponent(scenario)}#playground`);
  } catch (error) {
    const status = document.querySelector("#playground .playground");
    if (status) {
      const message = document.createElement("p");
      message.className = "playground-result";
      message.dataset.state = "blocked";
      message.textContent = `Could not load the fixed scenario: ${error.message}`;
      status.append(message);
    }
  }
}

document.addEventListener("submit", (event) => {
  const form = event.target.closest(".playground form");
  if (!form) return;
  event.preventDefault();
  showStaticScenario(new URL(form.action).pathname, new FormData(form).get("scenario"));
});

const initialScenario = new URLSearchParams(location.search).get("scenario");
if (initialScenario && document.querySelector("#playground form")) {
  showStaticScenario(location.pathname, initialScenario);
}
