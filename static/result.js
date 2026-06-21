(function () {
  const data = window.RESULT_DATA;
  const submitStatus = document.getElementById('submit-status');
  const shareBtn = document.getElementById('share-btn');

  // Submit result to backend
  submitStatus.classList.remove('hidden');

  fetch('/api/submit', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      medium: data.medium,
      scores: data.scores,
      totalScore: data.totalScore,
      highItemsCount: data.highItemsCount,
      resultLabel: data.resultLabel,
    }),
  })
    .then((res) => {
      submitStatus.textContent = res.ok ? '已保存' : '保存失败';
      setTimeout(() => {
        submitStatus.classList.add('hidden');
      }, 1500);
    })
    .catch(() => {
      submitStatus.textContent = '保存失败';
      setTimeout(() => {
        submitStatus.classList.add('hidden');
      }, 1500);
    });

  // Share button
  shareBtn.addEventListener('click', async () => {
    const shareText = `我在「习惯自测」中测出了「${data.resultLabel} · ${data.profile.mascot}」${data.profile.emoji}，你也来测测你和短视频/游戏/烟酒/槟榔的关系吧！`;
    const fullText = `${shareText} ${window.location.origin}`;

    // 1. Try native share first (mobile)
    if (navigator.share) {
      try {
        await navigator.share({
          title: '习惯自测',
          text: shareText,
          url: window.location.origin,
        });
        return;
      } catch {
        // User cancelled or not supported, continue to fallback
      }
    }

    // 2. Try clipboard copy (works on HTTP via execCommand fallback)
    if (copyText(fullText)) {
      showToast('已复制到剪贴板，去粘贴分享吧');
      return;
    }

    // 3. Final fallback: show modal with text
    showShareModal(fullText);
  });

  function copyText(text) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.position = 'fixed';
    textarea.style.left = '-9999px';
    textarea.style.top = '0';
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();

    try {
      const successful = document.execCommand('copy');
      document.body.removeChild(textarea);
      return successful;
    } catch (err) {
      document.body.removeChild(textarea);
      return false;
    }
  }

  function showShareModal(text) {
    const existing = document.querySelector('.share-modal');
    if (existing) existing.remove();

    const modal = document.createElement('div');
    modal.className = 'share-modal';
    modal.innerHTML = `
      <div class="share-modal-content">
        <h3>复制下方文字分享</h3>
        <textarea readonly>${text}</textarea>
        <button class="btn-primary" id="modal-copy-btn">复制文字</button>
        <button class="btn-secondary" id="modal-close-btn">关闭</button>
      </div>
    `;
    document.body.appendChild(modal);

    document.getElementById('modal-close-btn').addEventListener('click', () => {
      modal.remove();
    });

    document.getElementById('modal-copy-btn').addEventListener('click', () => {
      const textarea = modal.querySelector('textarea');
      textarea.select();
      if (document.execCommand('copy')) {
        showToast('已复制');
      } else {
        showToast('复制失败，请长按文字手动复制');
      }
    });
  }

  function showToast(message) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => {
      toast.remove();
    }, 2000);
  }
})();
