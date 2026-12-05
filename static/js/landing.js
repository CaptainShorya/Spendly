// landing.js — "See how it works" video modal

(function () {
    const openBtn = document.getElementById("lp-video-open");
    const modal = document.getElementById("lp-video-modal");
    const closeBtn = document.getElementById("lp-video-close");
    const frame = document.getElementById("lp-video-frame");

    // The video frame is optional: until a video exists the modal shows a
    // "coming soon" message instead.
    if (!openBtn || !modal || !closeBtn) return;

    function openModal() {
        // Load the video only when the modal opens.
        if (frame) frame.src = frame.dataset.src;
        modal.hidden = false;
        document.body.style.overflow = "hidden";
        closeBtn.focus();
    }

    function closeModal() {
        // Removing the src unloads the player, so the video stops completely.
        if (frame) frame.src = "";
        modal.hidden = true;
        document.body.style.overflow = "";
        openBtn.focus();
    }

    openBtn.addEventListener("click", openModal);
    closeBtn.addEventListener("click", closeModal);

    // Clicking the dark backdrop (outside the dialog) closes the modal.
    modal.addEventListener("click", function (event) {
        if (event.target === modal) closeModal();
    });

    // Escape key closes the modal too.
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && !modal.hidden) closeModal();
    });
})();
