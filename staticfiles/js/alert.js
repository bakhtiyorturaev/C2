/* ======================================================
   AUTO DISMISS ALERTS
====================================================== */

document.addEventListener("DOMContentLoaded", function () {

    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(alert => {
        setTimeout(() => {

            alert.classList.remove("show");

            setTimeout(() => {
                alert.remove();
            }, 300);

        }, 4000); // 4 soniyada yopiladi
    });

});