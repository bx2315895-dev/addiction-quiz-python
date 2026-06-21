(function () {
  const questions = window.QUESTIONS;
  const mediumId = window.MEDIUM_ID;
  const optionLabels = window.OPTION_LABELS;
  const optionValues = window.OPTION_VALUES;

  let currentIndex = 0;
  const scores = new Array(questions.length).fill(-1);

  const progressText = document.getElementById('progress-text');
  const progressPercent = document.getElementById('progress-percent');
  const progressFill = document.getElementById('progress-fill');
  const questionBadge = document.getElementById('question-badge');
  const questionText = document.getElementById('question-text');
  const optionsContainer = document.getElementById('options');

  function updateUI() {
    const q = questions[currentIndex];
    const progress = ((currentIndex + 1) / questions.length) * 100;

    progressText.textContent = `问题 ${q.id} / ${questions.length}`;
    progressPercent.textContent = `${Math.round(progress)}%`;
    progressFill.style.width = `${progress}%`;

    questionBadge.textContent = `问题 ${q.id}`;
    questionText.textContent = q.text;

    // Reset animation
    questionText.classList.remove('animate-slide-up');
    void questionText.offsetWidth;
    questionText.classList.add('animate-slide-up');

    const buttons = optionsContainer.querySelectorAll('.option-btn');
    buttons.forEach((btn) => {
      const value = parseInt(btn.dataset.value, 10);
      const indicator = btn.querySelector('.option-indicator svg');

      btn.classList.toggle('selected', scores[currentIndex] === value);

      if (scores[currentIndex] === value) {
        indicator.style.display = 'block';
      } else {
        indicator.style.display = 'none';
      }
    });
  }

  function selectOption(value) {
    scores[currentIndex] = value;

    const buttons = optionsContainer.querySelectorAll('.option-btn');
    buttons.forEach((btn) => {
      const btnValue = parseInt(btn.dataset.value, 10);
      const indicator = btn.querySelector('.option-indicator svg');
      btn.classList.toggle('selected', btnValue === value);
      indicator.style.display = btnValue === value ? 'block' : 'none';
    });

    if (currentIndex < questions.length - 1) {
      setTimeout(() => {
        currentIndex += 1;
        updateUI();
      }, 250);
    } else {
      const payload = { medium: mediumId, scores };
      const encoded = btoa(JSON.stringify(payload));
      window.location.href = `/result?d=${encoded}`;
    }
  }

  function renderOptions() {
    optionsContainer.innerHTML = '';
    optionLabels.forEach((label, index) => {
      const value = optionValues[index];
      const btn = document.createElement('button');
      btn.className = 'option-btn';
      btn.dataset.value = value;
      btn.dataset.index = index;
      btn.innerHTML = `
        <span>${label}</span>
        <span class="option-indicator">
          <svg viewBox="0 0 20 20" style="display: none;">
            <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd"></path>
          </svg>
        </span>
      `;
      btn.addEventListener('click', () => selectOption(value));
      optionsContainer.appendChild(btn);
    });
  }

  renderOptions();
  updateUI();
})();
