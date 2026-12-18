// Shared bill form (FR-09, FR-18): shows the right input for the split method
// and a running check. It only helps the user; the server validates everything.
(function () {
  var method = document.getElementById("split_method");
  var total = document.getElementById("total_amount");
  var summary = document.getElementById("split-summary");
  var help = document.getElementById("split-help");
  var header = document.getElementById("value-header");
  var table = document.getElementById("split-table");
  if (!method || !table) { return; }

  var HELP = {
    equal: "Everyone chosen pays the same. Spare cents go to the first people.",
    exact: "Type the exact amount each person owes. They must add up to the total.",
    percentage: "Type each person's percentage. They must add up to 100.",
    shares: "Type each person's number of shares (for example 2 for a double part)."
  };
  var HEADER = { exact: "Amount", percentage: "Percentage (%)", shares: "Shares" };

  function rows() { return table.querySelectorAll(".split-row"); }

  function update() {
    var m = method.value;
    var needsValues = m !== "equal";
    table.querySelectorAll(".split-value-col").forEach(function (cell) {
      cell.style.display = needsValues ? "" : "none";
    });
    header.textContent = HEADER[m] || "Value";
    help.textContent = HELP[m] || "";

    var sum = 0, chosen = 0;
    rows().forEach(function (row) {
      var box = row.querySelector(".split-include");
      var input = row.querySelector(".split-value");
      input.disabled = !box.checked || !needsValues;
      if (box.checked) { chosen += 1; sum += parseFloat(input.value) || 0; }
    });

    var totalValue = parseFloat(total.value) || 0;
    if (m === "equal" || chosen === 0) {
      summary.textContent = chosen + " participant(s) selected.";
      summary.className = "small fw-semibold";
      return;
    }
    var target = m === "exact" ? totalValue : (m === "percentage" ? 100 : null);
    if (target === null) {
      summary.textContent = "Total shares: " + sum;
      summary.className = "small fw-semibold";
    } else {
      var ok = Math.abs(sum - target) < 0.005;
      summary.textContent = "Entered " + sum.toFixed(2) + " of " + target.toFixed(2) +
        (ok ? " \u2713" : " (must be equal)");
      summary.className = "small fw-semibold " + (ok ? "text-success" : "text-danger");
    }
  }

  method.addEventListener("change", update);
  total.addEventListener("input", update);
  table.addEventListener("input", update);
  table.addEventListener("change", update);
  update();
})();
