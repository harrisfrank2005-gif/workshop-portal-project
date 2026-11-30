document.addEventListener("DOMContentLoaded", () => {
    // Mobile navigation drawer
    const navToggle = document.getElementById("nav-toggle");
    const navLinks = document.getElementById("nav-links");
    if (navToggle && navLinks) {
        navToggle.addEventListener("click", () => {
            const isOpen = navLinks.classList.toggle("open");
            navToggle.setAttribute("aria-expanded", String(isOpen));
        });
    }

    // Live profile image validation + thumbnail preview
    const fileInputs = document.querySelectorAll('input[type="file"].file-input');
    fileInputs.forEach((input) => {
        input.addEventListener("change", () => {
            clearFieldError(input);
            const file = input.files && input.files[0];
            const previewImg = document.getElementById("avatar-preview");
            if (!file) {
                if (previewImg) previewImg.hidden = true;
                return;
            }

            const allowedExts = (input.dataset.allowedExts || ".jpg,.jpeg,.png,.webp")
                .split(",")
                .map((e) => e.trim().toLowerCase());
            const maxBytes = Number(input.dataset.maxBytes || 2 * 1024 * 1024);
            const lowerName = file.name.toLowerCase();
            const hasValidExt = allowedExts.some((ext) => lowerName.endsWith(ext));

            if (!hasValidExt) {
                setFieldError(
                    input,
                    "Unsupported file type. Please choose a JPG, PNG, or WEBP image."
                );
                input.value = "";
                if (previewImg) previewImg.hidden = true;
                return;
            }

            if (file.size > maxBytes) {
                const maxMb = (maxBytes / (1024 * 1024)).toFixed(0);
                setFieldError(
                    input,
                    `Image is too large (${(file.size / (1024 * 1024)).toFixed(2)} MB). Max allowed is ${maxMb} MB.`
                );
                input.value = "";
                if (previewImg) previewImg.hidden = true;
                return;
            }

            if (previewImg) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    previewImg.src = e.target.result;
                    previewImg.hidden = false;
                };
                reader.readAsDataURL(file);
            }
        });
    });

    // Client-side validation for portal forms
    const validatedForms = document.querySelectorAll('form[data-validate="true"]');
    validatedForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            let valid = true;
            const inputs = form.querySelectorAll("input, select, textarea");

            inputs.forEach((field) => {
                if (field.type === "hidden" || field.type === "submit" || field.disabled) {
                    return;
                }
                clearFieldError(field);

                const val = field.value.trim();

                if (field.hasAttribute("required") && !val) {
                    setFieldError(field, "This field is required.");
                    valid = false;
                    return;
                }

                if (field.type === "email" && val) {
                    const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);
                    if (!emailOk) {
                        setFieldError(field, "Please enter a valid email address.");
                        valid = false;
                        return;
                    }
                }

                if (field.type === "number" && val) {
                    const num = Number(val);
                    const minVal = field.getAttribute("min");
                    const maxVal = field.getAttribute("max");
                    if (Number.isNaN(num) || !Number.isInteger(num)) {
                        setFieldError(field, "Please enter a whole number.");
                        valid = false;
                        return;
                    }
                    if (minVal !== null && num < Number(minVal)) {
                        setFieldError(field, `Value must be at least ${minVal}.`);
                        valid = false;
                        return;
                    }
                    if (maxVal !== null && num > Number(maxVal)) {
                        setFieldError(field, `Value cannot exceed ${maxVal}.`);
                        valid = false;
                        return;
                    }
                }

                if (field.type === "date" && val) {
                    const minDate = field.getAttribute("min");
                    if (minDate && val < minDate) {
                        setFieldError(field, "Date cannot be in the past.");
                        valid = false;
                        return;
                    }
                }

                const minLen = field.getAttribute("minlength");
                if (minLen && val && val.length < Number(minLen)) {
                    setFieldError(field, `Please enter at least ${minLen} characters.`);
                    valid = false;
                }
            });

            // Logical campus hours / duration check when both start_time and duration_minutes exist
            const startInput = form.querySelector('input[name="start_time"]');
            const durationInput = form.querySelector('input[name="duration_minutes"]');
            if (startInput && durationInput && startInput.value && durationInput.value) {
                const [hh, mm] = startInput.value.split(":").map(Number);
                const duration = Number(durationInput.value);
                if (!Number.isNaN(hh) && !Number.isNaN(mm) && !Number.isNaN(duration)) {
                    const startMinutes = hh * 60 + mm;
                    if (startMinutes < 7 * 60 || startMinutes > 21 * 60) {
                        setFieldError(
                            startInput,
                            "Sessions must start between 07:00 and 21:00."
                        );
                        valid = false;
                    } else if (startMinutes + duration > 22 * 60 + 30) {
                        setFieldError(
                            durationInput,
                            "Session end time cannot exceed 22:30."
                        );
                        valid = false;
                    }
                }
            }

            if (!valid) {
                event.preventDefault();
                const firstInvalid = form.querySelector(".is-invalid");
                if (firstInvalid) {
                    firstInvalid.focus();
                }
            }
        });
    });
});

function setFieldError(field, message) {
    field.classList.add("is-invalid");
    const group = field.closest(".form-group");
    if (!group) return;
    let err = group.querySelector(".client-error");
    if (!err) {
        err = document.createElement("p");
        err.className = "field-error client-error";
        err.setAttribute("role", "alert");
        group.appendChild(err);
    }
    err.textContent = message;
}

function clearFieldError(field) {
    field.classList.remove("is-invalid");
    const group = field.closest(".form-group");
    if (!group) return;
    const err = group.querySelector(".client-error");
    if (err) err.remove();
}
