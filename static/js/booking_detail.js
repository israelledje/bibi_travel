document.addEventListener('DOMContentLoaded', function() {
    const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
    const csrfToken = csrfInput ? csrfInput.value : null;
    const actionsContainer = document.querySelector('.booking-status-actions');
    const statusBadge = document.querySelector('.booking-status');

    if (!actionsContainer || !csrfToken) {
        return;
    }

    const updateUrl = actionsContainer.dataset.updateUrl;

    // Fonction pour mettre à jour le statut de la réservation
    function updateBookingStatus(action, targetStatus) {
        if (!updateUrl) {
            console.error('URL de mise à jour du statut introuvable');
            return;
        }

        const formData = new FormData();
        formData.append('action', action);

        fetch(updateUrl, {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest',
            },
            credentials: 'same-origin',
            body: formData
        })
        .then(async response => {
            if (!response.ok) {
                let errorMessage = 'Une erreur est survenue lors de la mise à jour du statut';
                try {
                    const data = await response.json();
                    if (data && data.message) {
                        errorMessage = data.message;
                    }
                } catch (err) {
                    // Ignorer, la réponse n'est pas en JSON (probablement une redirection)
                }
                throw new Error(errorMessage);
            }
            return response.json();
        })
        .then(data => {
            if (data.status === 'success') {
                // Mettre à jour le badge de statut
                if (statusBadge) {
                    statusBadge.textContent = data.new_status;
                    const newClass = data.new_status_code || targetStatus || action;
                    statusBadge.className = `booking-status ${newClass}`;
                }

                // Afficher le message de succès
                showNotification('success', data.message);

                // Recharger la page après un court délai
                setTimeout(() => {
                    window.location.reload();
                }, 1200);
            } else {
                showNotification('error', data.message || 'Impossible de mettre à jour la réservation.');
            }
        })
        .catch(error => {
            console.error('Erreur:', error);
            showNotification('error', error.message || 'Une erreur est survenue lors de la mise à jour du statut');
        });
    }

    // Fonction pour afficher les notifications
    function showNotification(type, message) {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type}`;
        notification.textContent = message;

        // Créer le conteneur de messages s'il n'existe pas
        let container = document.querySelector('.messages');
        if (!container) {
            container = document.createElement('div');
            container.className = 'messages';
            const wrapper = document.querySelector('.booking-detail-container');
            if (wrapper) {
                wrapper.prepend(container);
            } else {
                document.body.prepend(container);
            }
        }
        
        container.appendChild(notification);

        // Faire disparaître la notification après 5 secondes
        setTimeout(() => {
            notification.style.opacity = '0';
            setTimeout(() => notification.remove(), 500);
        }, 5000);
    }

    // Attacher les gestionnaires d'événements aux boutons
    actionsContainer.querySelectorAll('.status-btn').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const action = this.dataset.action;
            const targetStatus = this.dataset.statusTarget;
            if (action) {
                updateBookingStatus(action, targetStatus);
            }
        });
    });
});
