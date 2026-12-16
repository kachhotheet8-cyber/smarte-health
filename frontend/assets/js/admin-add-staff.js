// ============================================================
// ADMIN ADD STAFF JAVASCRIPT
// Simple code to switch between Doctor, Lab Assistant and
// Medical Store Owner forms.
// ============================================================

document.addEventListener("DOMContentLoaded", function () {
    const roleButtons = document.querySelectorAll(".role-option");
    const roleInput = document.getElementById("staffRole");
    const formTitle = document.getElementById("formTitle");
    const formSubtitle = document.getElementById("formSubtitle");
    const createButton = document.getElementById("createButton");

    const doctorFields = document.getElementById("doctorFields");
    const labFields = document.getElementById("labFields");
    const storeFields = document.getElementById("storeFields");

    const roleDetails = {
        doctor: {
            title: "Doctor Account",
            subtitle: "Enter the doctor's professional and login information.",
            button: "Create Doctor Account",
        },
        lab_assistant: {
            title: "Lab Assistant Account",
            subtitle: "Enter the lab assistant's department and login information.",
            button: "Create Lab Assistant Account",
        },
        store_owner: {
            title: "Medical Store Owner Account",
            subtitle: "Enter the store owner's business and login information.",
            button: "Create Store Owner Account",
        },
    };

    function setRequired(container, required) {
        if (!container) return;
        const fields = container.querySelectorAll("input, textarea");
        fields.forEach(function (field) {
            // Only make text fields required when that role needs them.
            if (required && (field.name === "specialization" || field.name === "qualification" || field.name === "clinic_address" || field.name === "store_name" || field.name === "store_address")) {
                field.required = true;
            } else if (!required) {
                field.required = false;
            }
        });
    }

    function showRole(role) {
        roleInput.value = role;

        roleButtons.forEach(function (button) {
            button.classList.toggle("active", button.dataset.role === role);
        });

        doctorFields.classList.toggle("hidden-fields", role !== "doctor");
        labFields.classList.toggle("hidden-fields", role !== "lab_assistant");
        storeFields.classList.toggle("hidden-fields", role !== "store_owner");

        setRequired(doctorFields, role === "doctor");
        setRequired(labFields, role === "lab_assistant");
        setRequired(storeFields, role === "store_owner");

        formTitle.textContent = roleDetails[role].title;
        formSubtitle.textContent = roleDetails[role].subtitle;
        createButton.innerHTML = roleDetails[role].button + " <span>→</span>";
    }

    roleButtons.forEach(function (button) {
        button.addEventListener("click", function () {
            showRole(button.dataset.role);
        });
    });

    // Confirm password before the form is submitted.
    const form = document.getElementById("staffForm");
    form.addEventListener("submit", function (event) {
        const password = document.getElementById("password").value;
        const confirmPassword = document.getElementById("confirm_password").value;

        if (password !== confirmPassword) {
            event.preventDefault();
            alert("Password and confirm password do not match.");
        }
    });
});
