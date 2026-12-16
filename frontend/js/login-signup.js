// login-signup.js
// Purpose: Switch between Login and Signup forms.

var container = document.getElementById("container");

// This function is called when the user clicks
// "Sign in here" or "Sign up here".
function toggle() {
    container.classList.toggle("sign-in");
    container.classList.toggle("sign-up");
}

// Show the Login form when the page opens.
setTimeout(function () {
    container.classList.add("sign-in");
}, 200);

// PASSWORD VISIBILITY: Lets users show or hide each password field.
document.querySelectorAll(".password-toggle").forEach(function (toggleButton) {
    toggleButton.addEventListener("click", function () {
        var targetId = this.getAttribute("data-target");
        var passwordInput = document.getElementById(targetId);
        var icon = this.querySelector("i");

        if (!passwordInput || !icon) {
            return;
        }

        var isHidden = passwordInput.type === "password";
        passwordInput.type = isHidden ? "text" : "password";
        icon.classList.toggle("bx-show", !isHidden);
        icon.classList.toggle("bx-hide", isHidden);
        this.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
        this.setAttribute("title", isHidden ? "Hide password" : "Show password");
    });
});
