// static/js/doctor.js
// Gracefully upgrades the "Confirm Treated" buttons to work over fetch
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-confirm-booking]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      // let the normal form fallback if JS fails
      e.preventDefault();

      const rowId   = btn.dataset.confirmBooking;
      const form    = btn.closest("form");
      const url     = form.action;
      const csrfElt = form.querySelector("input[name=csrf_token]");
      const csrft   = csrfElt ? csrfElt.value : null;

      try {
        const resp = await fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrft,
            Accept: "application/json",
          },
          body: "{}",
        });

        if (!resp.ok) throw new Error(await resp.text());

        // mark row green & disable button
        document.querySelector(`#row-${rowId}`).classList.add("table-success");
        btn.remove();
      } catch (err) {
        console.error(err);
        // fallback: submit normally
        form.submit();
      }
    });
  });
});
