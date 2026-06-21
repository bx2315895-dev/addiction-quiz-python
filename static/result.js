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

    if (navigator.share) {
      try {
        await navigator.share({
          title: '习惯自测',
          text: shareText,
          url: window.location.origin,
        });
      } catch {
        // User cancelled
      }
    } else {
      try {
        await navigator.clipboard.writeText(`${shareText} ${window.location.origin}`);
        showToast('已复制到剪贴板');
      } catch {
        showToast('复制失败，请手动截图');
      }
    }
  });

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
