// Script to ensure admin navigation works correctly
document.addEventListener('DOMContentLoaded', function() {
    // Fix for admin link visibility
    const adminLink = document.getElementById('admin-link');
    if (adminLink) {
        // Add a highlight effect
        adminLink.classList.add('visible');
        
        // Fix for mobile view
        const navbarToggler = document.querySelector('.navbar-toggler');
        if (navbarToggler) {
            // Make sure the mobile menu works properly
            navbarToggler.addEventListener('click', function() {
                setTimeout(function() {
                    adminLink.classList.add('visible');
                }, 100);
            });
        }
    }
});