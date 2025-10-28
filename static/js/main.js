// Custom JavaScript for WC Cleaners

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    if (tooltips.length > 0) {
        [...tooltips].map(tooltip => new bootstrap.Tooltip(tooltip));
    }
    
    // Initialize popovers
    const popovers = document.querySelectorAll('[data-bs-toggle="popover"]');
    if (popovers.length > 0) {
        [...popovers].map(popover => new bootstrap.Popover(popover));
    }
    
    // Ensure admin link is visible and working
    const adminLink = document.querySelector('.nav-link.text-danger');
    if (adminLink) {
        // Add a small animation on hover
        adminLink.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
        });
        
        adminLink.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    }
    
    // Fade in elements with fade-in class
    setTimeout(function() {
        document.querySelectorAll('.fade-in').forEach(element => {
            element.style.opacity = 1;
        });
    }, 100);
    
    // Back to top button functionality
    setupBackToTop();
    
    // Price calculator functionality
    setupPriceCalculator();
    
    // File upload previews
    setupFileUploads();
    
    // Testimonials functionality
    setupTestimonialsFiltering();
    
    // Testimonial submission form validation
    setupTestimonialForm();
    
    // Admin dashboard charts
    setupAdminCharts();
    
    // Quote progress indicator
    setupQuoteProgress();
});

// Back to top button functionality
function setupBackToTop() {
    const backToTopButton = document.querySelector('.back-to-top');
    if (!backToTopButton) return;
    
    // Initially hide the button
    backToTopButton.style.opacity = '0';
    backToTopButton.style.visibility = 'hidden';
    backToTopButton.style.transition = 'all 0.3s ease';
    
    window.addEventListener('scroll', () => {
        if (window.pageYOffset > 300) {
            backToTopButton.style.opacity = '1';
            backToTopButton.style.visibility = 'visible';
        } else {
            backToTopButton.style.opacity = '0';
            backToTopButton.style.visibility = 'hidden';
        }
    });
    
    backToTopButton.addEventListener('click', (e) => {
        e.preventDefault();
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
    
    // Setup admin dropdown to ensure visibility
    const adminDropdown = document.getElementById('adminDropdown');
    if (adminDropdown) {
        // Initialize the dropdown directly
        var dropdown = new bootstrap.Dropdown(adminDropdown, {
            autoClose: 'outside'
        });
        
        // Manual handling for show/hide
        adminDropdown.addEventListener('mouseenter', function() {
            dropdown.show();
        });
        
        // Get the dropdown menu
        const dropdownMenu = adminDropdown.nextElementSibling;
        if (dropdownMenu) {
            // Make sure the dropdown menu doesn't disappear when mouse is over it
            dropdownMenu.addEventListener('mouseenter', function() {
                dropdown.show();
            });
            
            // Hide when mouse leaves the menu
            dropdownMenu.addEventListener('mouseleave', function() {
                dropdown.hide();
            });
        }
    }
}

// Real-time price calculation
function setupPriceCalculator() {
    const calculatorForm = document.getElementById('quote-calculator-form');
    if (!calculatorForm) return;
    
    // Get all form inputs that affect price
    const priceInputs = calculatorForm.querySelectorAll('[data-affects-price]');
    
    // Add event listeners to all inputs
    priceInputs.forEach(input => {
        input.addEventListener('change', calculatePrice);
    });
    
    // Initial calculation
    calculatePrice();
    
    function calculatePrice() {
        const division = document.getElementById('division').value;
        const formData = new FormData(calculatorForm);
        const branchData = {};
        
        // Convert form data to JSON object
        for (const [key, value] of formData.entries()) {
            if (key.startsWith(division + '_')) {
                const fieldName = key.replace(division + '_', '');
                
                // Handle checkboxes
                if (calculatorForm.querySelector(`[name="${key}"]`).type === 'checkbox') {
                    branchData[fieldName] = value === 'on';
                } else {
                    branchData[fieldName] = value;
                }
            }
        }
        
        // Send AJAX request to calculate price
        fetch('/calculate-price', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                division: division,
                branch_data: branchData
            }),
        })
        .then(response => response.json())
        .then(data => {
            const priceDisplay = document.getElementById('price-estimate');
            if (priceDisplay) {
                // Animate price change
                const currentPrice = parseFloat(priceDisplay.dataset.price || 0);
                const newPrice = data.price;
                priceDisplay.dataset.price = newPrice;
                
                animateValue(priceDisplay, currentPrice, newPrice, 500);
            }
        })
        .catch(error => {
            console.error('Error calculating price:', error);
        });
    }
    
    function animateValue(element, start, end, duration) {
        let startTimestamp = null;
        const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            const currentValue = Math.floor(progress * (end - start) + start);
            element.textContent = `$${currentValue}`;
            if (progress < 1) {
                window.requestAnimationFrame(step);
            }
        };
        window.requestAnimationFrame(step);
    }
}

// File upload previews
function setupFileUploads() {
    const fileInputs = document.querySelectorAll('.custom-file-input');
    
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const previewContainer = document.getElementById(`preview-${this.id}`);
            if (!previewContainer) return;
            
            previewContainer.innerHTML = '';
            
            if (this.files) {
                for (let i = 0; i < this.files.length; i++) {
                    const file = this.files[i];
                    if (!file.type.match('image.*')) continue;
                    
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        const preview = document.createElement('div');
                        preview.className = 'col-4 mb-3';
                        preview.innerHTML = `
                            <div class="card">
                                <img src="${e.target.result}" class="card-img-top img-preview">
                                <div class="card-body p-2">
                                    <p class="card-text small text-truncate">${file.name}</p>
                                </div>
                            </div>
                        `;
                        previewContainer.appendChild(preview);
                    }
                    reader.readAsDataURL(file);
                }
            }
        });
    });
}

// Testimonials page functionality
function setupTestimonialsFiltering() {
    const container = document.getElementById('testimonials-container');
    if (!container) return;
    
    // Get filter elements
    const sortSelect = document.getElementById('testimonial-sort');
    const allButton = document.getElementById('view-all');
    const cleaningButton = document.getElementById('view-cleaning');
    const maintenanceButton = document.getElementById('view-maintenance');
    const wasteButton = document.getElementById('view-waste');
    const resetFiltersButton = document.getElementById('reset-filters');
    const noFilteredResults = document.getElementById('no-filtered-results');
    
    // Get all testimonial items
    const testimonialItems = container.querySelectorAll('.testimonial-item');
    
    // Apply sorting
    if (sortSelect) {
        sortSelect.addEventListener('change', function() {
            const sortBy = this.value;
            const items = Array.from(testimonialItems);
            
            items.sort((a, b) => {
                if (sortBy === 'recent') {
                    const dateA = new Date(a.dataset.date);
                    const dateB = new Date(b.dataset.date);
                    return dateB - dateA;
                } else if (sortBy === 'rating-high') {
                    return parseFloat(b.dataset.rating) - parseFloat(a.dataset.rating);
                } else if (sortBy === 'rating-low') {
                    return parseFloat(a.dataset.rating) - parseFloat(b.dataset.rating);
                }
                return 0;
            });
            
            // Reorder items in DOM
            items.forEach(item => container.appendChild(item));
            
            // Apply current filter after sorting
            applyCurrentFilter();
        });
    }
    
    // Apply filters
    if (allButton && cleaningButton && maintenanceButton && wasteButton) {
        [allButton, cleaningButton, maintenanceButton, wasteButton].forEach(btn => {
            btn.addEventListener('click', function() {
                // Remove active class from all buttons
                [allButton, cleaningButton, maintenanceButton, wasteButton].forEach(b => 
                    b.classList.remove('active'));
                
                // Add active class to clicked button
                this.classList.add('active');
                
                applyCurrentFilter();
            });
        });
    }
    
    // Reset filters
    if (resetFiltersButton) {
        resetFiltersButton.addEventListener('click', function() {
            if (allButton) allButton.classList.add('active');
            if (cleaningButton) cleaningButton.classList.remove('active');
            if (maintenanceButton) maintenanceButton.classList.remove('active');
            if (wasteButton) wasteButton.classList.remove('active');
            if (sortSelect) sortSelect.value = 'recent';
            
            applyCurrentFilter();
        });
    }
    
    // Expand/collapse testimonial text
    testimonialItems.forEach(item => {
        const content = item.querySelector('.testimonial-content');
        if (content && content.textContent.length > 150) {
            const fullText = content.textContent;
            const shortText = fullText.substring(0, 150) + '...';
            
            content.textContent = shortText;
            content.dataset.fullText = fullText;
            content.dataset.shortText = shortText;
            content.dataset.expanded = 'false';
            
            const expandBtn = document.createElement('button');
            expandBtn.classList.add('btn', 'btn-link', 'btn-sm', 'p-0', 'text-decoration-none');
            expandBtn.textContent = 'Read More';
            
            expandBtn.addEventListener('click', function() {
                if (content.dataset.expanded === 'false') {
                    content.textContent = content.dataset.fullText;
                    content.dataset.expanded = 'true';
                    expandBtn.textContent = 'Read Less';
                } else {
                    content.textContent = content.dataset.shortText;
                    content.dataset.expanded = 'false';
                    expandBtn.textContent = 'Read More';
                }
            });
            
            const contentParent = content.parentElement;
            content.parentNode.insertBefore(expandBtn, content.nextSibling);
        }
    });
    
    // Helper function to apply current filter
    function applyCurrentFilter() {
        // Get current active filter button
        let activeFilter = 'all';
        if (cleaningButton && cleaningButton.classList.contains('active')) {
            activeFilter = 'cleaning';
        } else if (maintenanceButton && maintenanceButton.classList.contains('active')) {
            activeFilter = 'maintenance';
        } else if (wasteButton && wasteButton.classList.contains('active')) {
            activeFilter = 'waste';
        }
        
        // Filter items
        let visibleCount = 0;
        testimonialItems.forEach(item => {
            const service = item.dataset.service;
            if (activeFilter === 'all' || service.includes(activeFilter.toLowerCase())) {
                item.classList.remove('d-none');
                visibleCount++;
            } else {
                item.classList.add('d-none');
            }
        });
        
        // Show or hide "no results" message
        if (visibleCount === 0 && testimonialItems.length > 0) {
            if (noFilteredResults) noFilteredResults.classList.remove('d-none');
        } else {
            if (noFilteredResults) noFilteredResults.classList.add('d-none');
        }
    }
    
    // Initial filter application
    applyCurrentFilter();
}

// Testimonial form validation
function setupTestimonialForm() {
    const testimonialForm = document.getElementById('testimonial-form');
    if (!testimonialForm) return;
    
    // Character counter for testimonial content
    const contentTextarea = testimonialForm.querySelector('#content');
    const charCount = testimonialForm.querySelector('#char-count');
    
    if (contentTextarea && charCount) {
        // Initial count update
        charCount.textContent = contentTextarea.value.length;
        
        // Update character count on input
        contentTextarea.addEventListener('input', function() {
            const count = this.value.length;
            charCount.textContent = count;
            
            // Visual feedback for character count
            if (count < 10) {
                charCount.classList.add('text-danger');
                charCount.classList.remove('text-success');
            } else if (count > 400) {
                charCount.classList.add('text-warning');
                charCount.classList.remove('text-success', 'text-danger');
            } else {
                charCount.classList.add('text-success');
                charCount.classList.remove('text-danger', 'text-warning');
            }
            
            // Limit to 500 characters
            if (count > 500) {
                this.value = this.value.substring(0, 500);
                charCount.textContent = 500;
            }
        });
    }
    
    // Live validation on input
    const requiredFields = testimonialForm.querySelectorAll('[required]');
    requiredFields.forEach(field => {
        field.addEventListener('blur', () => {
            validateField(field);
        });
        
        field.addEventListener('input', () => {
            if (field.classList.contains('is-invalid')) {
                validateField(field);
            }
        });
    });
    
    // Email validation
    const emailField = testimonialForm.querySelector('#email');
    if (emailField) {
        emailField.addEventListener('blur', () => {
            if (emailField.value.trim() && !isValidEmail(emailField.value.trim())) {
                emailField.classList.add('is-invalid');
                
                const feedback = document.createElement('div');
                feedback.className = 'invalid-feedback';
                feedback.textContent = 'Please enter a valid email address.';
                
                const existingFeedback = emailField.nextElementSibling;
                if (existingFeedback && existingFeedback.classList.contains('invalid-feedback')) {
                    existingFeedback.textContent = feedback.textContent;
                } else if (existingFeedback && existingFeedback.classList.contains('form-text')) {
                    emailField.parentNode.insertBefore(feedback, existingFeedback.nextSibling);
                } else {
                    emailField.parentNode.insertBefore(feedback, emailField.nextSibling);
                }
            }
        });
    }
    
    // Service type validation
    const serviceTypeRadios = testimonialForm.querySelectorAll('[name="service_type"]');
    const serviceTypeFeedback = document.getElementById('service-type-feedback');
    
    if (serviceTypeRadios.length && serviceTypeFeedback) {
        serviceTypeRadios.forEach(radio => {
            radio.addEventListener('change', () => {
                let checked = false;
                serviceTypeRadios.forEach(r => {
                    if (r.checked) checked = true;
                });
                
                if (checked) {
                    serviceTypeFeedback.textContent = '';
                } else {
                    serviceTypeFeedback.textContent = 'Please select a service type.';
                }
            });
        });
    }
    
    // Star rating visual feedback
    const ratingInputs = testimonialForm.querySelectorAll('[name="rating"]');
    if (ratingInputs.length) {
        // Set initial state (5 stars)
        const ratingLabels = testimonialForm.querySelectorAll('.btn-outline-warning');
        ratingLabels.forEach(label => {
            label.classList.add('active');
        });
        
        // Handle changes
        ratingInputs.forEach(input => {
            input.addEventListener('change', function() {
                const ratingValue = parseInt(this.value);
                
                ratingLabels.forEach((label, index) => {
                    if (index < ratingValue) {
                        label.classList.add('active');
                    } else {
                        label.classList.remove('active');
                    }
                });
            });
        });
    }
    
    // Form submission
    testimonialForm.addEventListener('submit', function(event) {
        event.preventDefault(); // Always prevent default to handle validation
        
        let isValid = true;
        
        // Validate all required fields
        requiredFields.forEach(field => {
            if (!validateField(field)) {
                isValid = false;
            }
        });
        
        // Validate email
        if (emailField && emailField.value.trim() && !isValidEmail(emailField.value.trim())) {
            isValid = false;
            emailField.classList.add('is-invalid');
        }
        
        // Validate service type
        let serviceTypeSelected = false;
        serviceTypeRadios.forEach(radio => {
            if (radio.checked) serviceTypeSelected = true;
        });
        
        if (!serviceTypeSelected) {
            isValid = false;
            if (serviceTypeFeedback) {
                serviceTypeFeedback.textContent = 'Please select a service type.';
            }
        }
        
        // Validate content length
        if (contentTextarea && contentTextarea.value.trim().length < 10) {
            isValid = false;
            contentTextarea.classList.add('is-invalid');
            
            const feedback = contentTextarea.parentNode.querySelector('.invalid-feedback');
            if (feedback) {
                feedback.textContent = 'Please provide a testimonial with at least 10 characters.';
            } else {
                const newFeedback = document.createElement('div');
                newFeedback.className = 'invalid-feedback';
                newFeedback.textContent = 'Please provide a testimonial with at least 10 characters.';
                contentTextarea.parentNode.appendChild(newFeedback);
            }
        }
        
        // Submit if valid
        if (isValid) {
            // Show loading spinner
            const submitBtn = testimonialForm.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Submitting...';
            
            // Submit the form
            testimonialForm.submit();
            
            // Re-enable button after a timeout (in case of network issues)
            setTimeout(() => {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
            }, 5000);
        } else {
            // Scroll to the first invalid element
            const firstInvalid = testimonialForm.querySelector('.is-invalid');
            if (firstInvalid) {
                firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
                firstInvalid.focus();
            }
        }
    });
    
    // Helper functions
    function validateField(field) {
        if (!field.value.trim()) {
            field.classList.add('is-invalid');
            return false;
        } else {
            field.classList.remove('is-invalid');
            return true;
        }
    }
    
    function isValidEmail(email) {
        const re = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
        return re.test(email);
    }
}

// Admin dashboard charts using Chart.js
function setupAdminCharts() {
    // Only run on admin dashboard
    if (!document.getElementById('quotations-chart')) return;
    
    // Get chart data from data attributes
    const quotationsChart = document.getElementById('quotations-chart');
    const divisionData = JSON.parse(quotationsChart.dataset.divisions || '{}');
    const divisionLabels = Object.keys(divisionData);
    const divisionCounts = Object.values(divisionData);
    
    // Create divisions chart
    new Chart(quotationsChart, {
        type: 'doughnut',
        data: {
            labels: divisionLabels,
            datasets: [{
                data: divisionCounts,
                backgroundColor: [
                    '#3498db',
                    '#2ecc71',
                    '#e74c3c',
                    '#f39c12',
                    '#9b59b6'
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
    
    // Get status chart data
    const statusChart = document.getElementById('status-chart');
    if (statusChart) {
        const statusData = JSON.parse(statusChart.dataset.status || '{}');
        const statusLabels = Object.keys(statusData);
        const statusCounts = Object.values(statusData);
        
        // Create status chart
        new Chart(statusChart, {
            type: 'bar',
            data: {
                labels: statusLabels,
                datasets: [{
                    label: 'Quotations by Status',
                    data: statusCounts,
                    backgroundColor: [
                        '#f39c12',
                        '#2ecc71',
                        '#3498db',
                        '#e74c3c',
                        '#95a5a6'
                    ],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
}

// Quote progress indicator
function setupQuoteProgress() {
    const progressBar = document.querySelector('.quote-progress');
    if (!progressBar) return;
    
    const currentStep = parseInt(progressBar.dataset.currentStep || 1);
    const steps = progressBar.querySelectorAll('.quote-step');
    
    steps.forEach((step, index) => {
        const stepNumber = index + 1;
        
        if (stepNumber < currentStep) {
            step.classList.add('completed');
        } else if (stepNumber === currentStep) {
            step.classList.add('active');
        }
    });
}