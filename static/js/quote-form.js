// Quote Division selection
document.addEventListener('DOMContentLoaded', function() {
    // Service option selection
    const serviceOptions = document.querySelectorAll('.service-option');
    if (serviceOptions.length) {
        serviceOptions.forEach(option => {
            option.addEventListener('click', function() {
                // Remove selected class from all options
                serviceOptions.forEach(opt => {
                    opt.classList.remove('selected');
                });
                
                // Add selected class to clicked option
                this.classList.add('selected');
                
                // Set the radio button value
                const division = this.dataset.division;
                const radioBtn = document.getElementById(`${division}-radio`);
                if (radioBtn) {
                    radioBtn.checked = true;
                }
                
                // Enable the continue button
                const continueBtn = document.getElementById('continue-btn');
                if (continueBtn) {
                    continueBtn.disabled = false;
                    continueBtn.classList.remove('btn-secondary');
                    continueBtn.classList.add('btn-primary');
                }
            });
        });
    }

    // Form submission
    const divisionForm = document.getElementById('division-form');
    if (divisionForm) {
        divisionForm.addEventListener('submit', function(e) {
            const selectedOption = document.querySelector('.service-option.selected');
            if (!selectedOption) {
                e.preventDefault();
                alert('Please select a service category');
            }
        });
    }
});