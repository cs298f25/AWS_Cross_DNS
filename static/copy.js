document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
        const source = document.querySelector(button.getAttribute("data-copy"));
        if (!source) {
            return;
        }
        const text = (source.value || source.textContent || "").trim();
        try {
            await navigator.clipboard.writeText(text);
            const original = button.textContent;
            button.textContent = "Copied";
            window.setTimeout(() => {
                button.textContent = original;
            }, 1500);
        } catch (error) {
            if (typeof source.select === "function") {
                source.select();
            }
        }
    });
});
