/* Shared top navigation: one list, so every page shows the same tabs. */
(function () {
  const tabs = [
    ["index.html", "Overview"], ["isms.html", "ISMS Compliance"], ["iam.html", "IAM Access Controls"],
    ["refresh.html", "BI Refresh Ops"], ["budget.html", "OD Budget & Initiatives"],
    ["glossary.html", "Abbreviations"], ["guide.html", "Guide"],
  ];
  const here = (location.pathname.split("/").pop() || "index.html");
  const nav = document.querySelector("nav.tabs");
  if (!nav) return;
  nav.replaceChildren();
  for (const [href, label] of tabs) {
    const a = document.createElement("a");
    a.href = href; a.textContent = label;
    if (href === here) a.setAttribute("aria-current", "page");
    nav.appendChild(a);
  }
})();
