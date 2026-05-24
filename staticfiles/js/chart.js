/* ======================================================
   CHART HELPER FUNCTIONS
====================================================== */

function createBarChart(elementId, labels, data, colors = []) {

    const ctx = document.getElementById(elementId);

    if (!ctx) return;

    new Chart(ctx, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                label: "Data",
                data: data,
                backgroundColor: colors.length ? colors : "#0d6efd"
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });
}


function createPieChart(elementId, labels, data, colors = []) {

    const ctx = document.getElementById(elementId);

    if (!ctx) return;

    new Chart(ctx, {
        type: "pie",
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors.length
                    ? colors
                    : ["#198754", "#dc3545", "#ffc107"]
            }]
        },
        options: {
            responsive: true
        }
    });
}


function createLineChart(elementId, labels, data, borderColor = "#198754") {

    const ctx = document.getElementById(elementId);

    if (!ctx) return;

    new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: "Trend",
                data: data,
                borderColor: borderColor,
                fill: false,
                tension: 0.3
            }]
        },
        options: {
            responsive: true
        }
    });
}