(function () {
	'use strict';

	var menuToggle = document.getElementById('menu-toggle');
	var menu = document.getElementById('footer-menu');
	var creditsOverlay = document.getElementById('credits-overlay');
	var creditsToggle = document.getElementById('credits-toggle');
	var creditsClose = document.getElementById('credits-close');
	var contactOverlay = document.getElementById('contact-overlay');
	var contactClose = document.getElementById('contact-close');
	var contactButton = document.getElementById('footer-contact');
	var meetingOverlay = document.getElementById('meeting-overlay');
	var meetingClose = document.getElementById('meeting-close');
	var meetingButton = document.getElementById('footer-book-meeting');
	var scrollCue = document.querySelector('.scroll-down');
	var mainContent = document.getElementById('main-content');
	var previousOverflow = '';

	function setMenuOpen(open) {
		menu.hidden = !open;
		menuToggle.setAttribute('aria-expanded', String(open));
		menuToggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
	}

	function openCredits() {
		setMenuOpen(false);
		previousOverflow = document.body.style.overflow;
		document.body.style.overflow = 'hidden';
		creditsOverlay.hidden = false;
		creditsClose.focus();
	}

	function closeCredits() {
		creditsOverlay.hidden = true;
		document.body.style.overflow = previousOverflow;
		creditsToggle.focus();
	}

	function openContact() {
		setMenuOpen(false);
		previousOverflow = document.body.style.overflow;
		document.body.style.overflow = 'hidden';
		contactOverlay.hidden = false;
		contactClose.focus();
	}

	function closeContact() {
		contactOverlay.hidden = true;
		document.body.style.overflow = previousOverflow;
		contactButton.focus();
	}

	function openMeeting() {
		setMenuOpen(false);
		previousOverflow = document.body.style.overflow;
		document.body.style.overflow = 'hidden';
		meetingOverlay.hidden = false;
		meetingClose.focus();
	}

	function closeMeeting() {
		meetingOverlay.hidden = true;
		document.body.style.overflow = previousOverflow;
		meetingButton.focus();
	}

	function showMainContent(target) {
		(target || mainContent).scrollIntoView({ behavior: 'smooth', block: 'start' });
	}

	function showSlideshow() {
		window.scrollTo({ top: 0, behavior: 'smooth' });
	}

	menuToggle.addEventListener('click', function () {
		setMenuOpen(menu.hidden);
	});

	menu.querySelectorAll('a').forEach(function (link) {
		link.addEventListener('click', function (event) {
			setMenuOpen(false);
			var href = link.getAttribute('href');
			if (!href || href.charAt(0) !== '#') {
				return;
			}
			event.preventDefault();
			if (href === '#slideshow') {
				showSlideshow();
				return;
			}
			showMainContent(document.getElementById(href.slice(1)) || mainContent);
		});
	});

	menu.querySelector('.menu-credits').addEventListener('click', openCredits);
	creditsToggle.addEventListener('click', openCredits);
	creditsClose.addEventListener('click', closeCredits);
	contactButton.addEventListener('click', openContact);
	contactClose.addEventListener('click', closeContact);
	meetingButton.addEventListener('click', openMeeting);
	meetingClose.addEventListener('click', closeMeeting);
	scrollCue.addEventListener('click', function (event) {
		event.preventDefault();
		showMainContent(mainContent);
	});
	creditsOverlay.addEventListener('click', function (event) {
		if (event.target === creditsOverlay) {
			closeCredits();
		}
	});
	contactOverlay.addEventListener('click', function (event) {
		if (event.target === contactOverlay) {
			closeContact();
		}
	});
	meetingOverlay.addEventListener('click', function (event) {
		if (event.target === meetingOverlay) {
			closeMeeting();
		}
	});

	document.addEventListener('click', function (event) {
		if (!menu.hidden && !event.target.closest('.site-footer')) {
			setMenuOpen(false);
		}
	});

	document.addEventListener('keydown', function (event) {
		if (event.key === 'Escape') {
			if (!creditsOverlay.hidden) {
				closeCredits();
			} else if (!contactOverlay.hidden) {
				closeContact();
			} else if (!meetingOverlay.hidden) {
				closeMeeting();
			} else if (!menu.hidden) {
				setMenuOpen(false);
				menuToggle.focus();
			}
		}
	});

	var year = new Date().getFullYear();
	document.getElementById('copyright-year').textContent = year;
	document.querySelector('.overlay-year').textContent = year;
}());
