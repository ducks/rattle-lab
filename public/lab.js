const puzzle = document.querySelector("#puzzle");
if (puzzle) {
  const patterns = JSON.parse(puzzle.dataset.patterns);
  const target = Number(puzzle.dataset.target);
  const cells = [];
  let selected = 0;
  function show(mask) {
    selected = mask;
    let total = patterns.filter(
      (pattern) => ((pattern ^ target) & mask) === 0,
    ).length;
    puzzle.querySelector("output").textContent =
      total.toLocaleString("en-US") +
      (total === 1 ? " picture fits" : " pictures fit");
    for (const { button, bit, x, y } of cells) {
      const value = mask & bit ? Number(Boolean(target & bit)) : "?";
      button.textContent = value;
      button.setAttribute("aria-pressed", String(Boolean(mask & bit)));
      button.setAttribute(
        "aria-label",
        "Column " +
          (x + 1) +
          ", row " +
          (4 - y) +
          ", " +
          (value === "?" ? "hidden" : value),
      );
    }
  }
  for (let y = 3; y >= 0; y--)
    for (let x = 0; x < 4; x++) {
      const bit = 1 << (x * 4 + y);
      const button = document.createElement("button");
      cells.push({ button, bit, x, y });
      button.onclick = () => show(selected ^ bit);
      puzzle.querySelector(".grid").append(button);
    }
  for (const button of puzzle.querySelectorAll("[data-set]"))
    button.onclick = () => show(Number(button.dataset.set));
  show(0);
  puzzle.hidden = false;
}
if (navigator.clipboard)
  for (const pre of document.querySelectorAll(".commands")) {
    const button = document.createElement("button");
    button.textContent = "Copy commands";
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(pre.textContent);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select commands above to copy";
      }
    };
    pre.after(button);
  }

const swap = document.querySelector(".swap");
if (swap) {
  const choice = swap.querySelector("select");
  const result = swap.querySelector("output");
  const initial = result.textContent;
  swap.querySelector("div").hidden = false;
  choice.onchange = () => {
    for (const dot of swap.querySelectorAll("[data-test]"))
      dot.classList.toggle("removed", dot.dataset.test === choice.value);
    result.textContent = choice.selectedOptions[0].dataset.result || initial;
  };
  choice.onchange();
}
