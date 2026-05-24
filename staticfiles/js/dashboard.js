/* ======================================================
   DASHBOARD GENERAL FUNCTIONS
====================================================== */

document.addEventListener("DOMContentLoaded", function () {

    // KPI hover animation (subtle shadow effect)
    const kpiCards = document.querySelectorAll(".kpi-card");

    kpiCards.forEach(card => {
        card.addEventListener("mouseenter", () => {
            card.style.boxShadow = "0 6px 18px rgba(0,0,0,0.1)";
        });

        card.addEventListener("mouseleave", () => {
            card.style.boxShadow = "none";
        });
    });

});