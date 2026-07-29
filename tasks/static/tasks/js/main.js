// CollabFlow Frontend Interactions

document.addEventListener('DOMContentLoaded', function() {
    // 1. Mobile Sidebar Toggle
    const mobileToggle = document.getElementById('mobile-sidebar-toggle');
    const sidebar = document.getElementById('sidebar');

    if (mobileToggle && sidebar) {
        mobileToggle.addEventListener('click', function(e) {
            e.stopPropagation();
            sidebar.classList.toggle('open');
        });

        // Close sidebar if clicked outside of it on mobile
        document.addEventListener('click', function(event) {
            const isClickInside = sidebar.contains(event.target) || mobileToggle.contains(event.target);
            if (!isClickInside && sidebar.classList.contains('open')) {
                sidebar.classList.remove('open');
            }
        });
    }

    // 2. Dynamic Register Role Passcode Form Toggle
    const roleSelect = document.getElementById('id_role');
    const passcodeGroup = document.getElementById('passcode-group');

    if (roleSelect && passcodeGroup) {
        // Function to toggle passcode visibility
        function togglePasscodeGroup() {
            if (roleSelect.value === 'MANAGER') {
                passcodeGroup.style.display = 'block';
                const input = passcodeGroup.querySelector('input');
                if (input) input.setAttribute('required', 'required');
            } else {
                passcodeGroup.style.display = 'none';
                const input = passcodeGroup.querySelector('input');
                if (input) input.removeAttribute('required');
            }
        }

        // Initialize on load
        togglePasscodeGroup();

        // Listen for changes
        roleSelect.addEventListener('change', togglePasscodeGroup);
    }

    // 3. Auto Fade-out Toast Notifications
    const alerts = document.querySelectorAll('.alert-message');
    alerts.forEach(function(alert) {
        // Fade out after 4 seconds
        setTimeout(function() {
            alert.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            
            // Remove from DOM after transition finishes
            setTimeout(function() {
                alert.remove();
            }, 500);
        }, 4000);

        // Allow manual close
        const closeBtn = alert.querySelector('.alert-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', function() {
                alert.remove();
            });
        }
    });

    // 4. Comment attachment feedback and form resilience
    const commentFileInputs = document.querySelectorAll('form[enctype="multipart/form-data"] input[type="file"]');
    commentFileInputs.forEach(function(fileInput) {
        const feedback = fileInput.parentElement?.querySelector('[data-file-feedback]');
        if (feedback) {
            feedback.textContent = 'No file selected';
            fileInput.addEventListener('change', function() {
                const selectedFile = this.files && this.files.length > 0 ? this.files[0].name : 'No file selected';
                feedback.textContent = selectedFile;
            });
        }
    });

    // 5. Premium Light/Dark Theme Toggle
    const themeToggle = document.getElementById('theme-toggle');
    const themeIcon = document.getElementById('theme-icon');

    if (themeToggle && themeIcon) {
        // Initialize theme from localStorage
        const currentTheme = localStorage.getItem('theme') || 'dark';
        if (currentTheme === 'light') {
            document.body.classList.add('light-theme');
            if (themeIcon) {
                themeIcon.classList.remove('fa-moon');
                themeIcon.classList.add('fa-sun');
            }
        }

        themeToggle.addEventListener('click', function(e) {
            e.preventDefault();
            document.body.classList.toggle('light-theme');
            
            let theme = 'dark';
            if (document.body.classList.contains('light-theme')) {
                theme = 'light';
                if (themeIcon) {
                    themeIcon.classList.remove('fa-moon');
                    themeIcon.classList.add('fa-sun');
                }
            } else {
                if (themeIcon) {
                    themeIcon.classList.remove('fa-sun');
                    themeIcon.classList.add('fa-moon');
                }
            }
            
            localStorage.setItem('theme', theme);
        });
    }
});
