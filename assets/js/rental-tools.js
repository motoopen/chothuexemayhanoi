(() => {
  const form = document.querySelector('#rental-tool');
  if (!form) return;
  const status = form.querySelector('[role=status]');
  const result = form.querySelector('textarea');
  const en = document.documentElement.lang === 'en';
  const currency = value => value.toLocaleString('vi-VN') + ' đ';
  const field = name => form.elements.namedItem(name);
  const value = name => field(name).value.trim();
  const mode = form.dataset.tool;
  const fmt = x => new Date(x).toLocaleString(en ? 'en-GB' : 'vi-VN', {dateStyle:'medium', timeStyle:'short'});
  function update() {
    status.textContent = '';
    const lines = [form.dataset.subject];
    if (mode === 'price') {
      const rate = Number(value('rate')), count = Number(value('count'));
      const hire = rate * (value('unit') === 'day' ? count : 1);
      const total = hire + Number(value('out')) + Number(value('back')) + Number(value('other'));
      if (!rate || !form.checkValidity()) {
        result.value = '';
        status.textContent = 'Điền đơn giá và số ngày tính tiền hợp lệ để xem dự toán.';
        return;
      }
      const missing = ['out','back','other','deposit'].filter(k => !value(k)).map(k => field(k).dataset.label);
      lines.push(field('bike').selectedOptions[0].text + ', ' + count + ' ngày',
        'Tiền thuê: ' + currency(hire),
        'Chi phí tạm tính (chưa gồm cọc): ' + currency(total),
        'Cọc: ' + (value('deposit') ? currency(+value('deposit')) : 'chưa rõ'),
        'Ngân sách kể cả cọc đã nhập: ' + currency(total + Number(value('deposit'))));
      if (missing.length) lines.push('Chưa tính: ' + missing.join(', '));
    } else if (mode === 'fit') {
      lines.push(value('kind') === 's' ? 'Hãy hỏi Wave và một xe số tương đương mà bạn quen lái. So tầm với cần số và khả năng dắt lùi.' :
        value('kind') === 'a' ? 'Thử Vision và Click hoặc Mio nếu còn xe. So chiều rộng yên và tầm với tay phanh.' :
        'So Wave và Vision nếu bạn đủ điều kiện lái cả hai. Thử cùng một lối dắt xe để chọn.');
      lines.push(value('feet') === 'yes' ? 'Ưu tiên chống chân vững, thử với giày đi đường và không chọn nếu phải trượt khỏi yên.' : 'Thử quay tay lái khi đứng yên để xem có vướng đầu gối.');
      lines.push(value('bags') === 'large' ? 'Gửi vali trước, không chọn xe theo nhu cầu đặt vali ở chỗ để chân.' : 'Mang túi tới thử cốp và kiểm tra khóa.');
      if (value('people') === '2') lines.push('Cần thử chỗ ngồi sau, tay vịn, gác chân và hai mũ.');
    } else if (mode === 'area') {
      const area = value('area');
      const note = {
        'Long Biên':'So phí giao với việc tự đến số 114 Nguyễn Văn Cừ.',
        'Gia Lâm':'Cho biết tên khu, tòa nhà và cổng hẹn.',
        'Phố Cổ':'Kiểm tra lối xe vào đúng giờ hẹn và chọn điểm ngoài ngõ nếu cần.',
        'Hoàn Kiếm':'Gửi số nhà và mốc trên cùng phía đường, kiểm tra giờ hạn chế xe.',
        'Ba Đình':'Ghi tên cổng và đường đối diện nơi bạn đứng.',
        'Tây Hồ':'Chọn lối ra đường lớn gần nơi ở, tránh ghim giữa hồ.',
        'Hai Bà Trưng':'Xác nhận cổng khách và chỗ dừng trước tòa nhà.',
        'Cầu Giấy':'Nêu rõ tên sảnh và lối xe vào khu văn phòng.',
        'Hoàng Mai':'Nếu gần bến, nhắn đúng cổng bạn đi ra.'
      }[area];
      lines.push(note ? area + ' thuộc khu vực có thể hỏi giao. ' + note : 'Cần kiểm tra riêng địa chỉ này. Bạn có thể hỏi nhận tại Long Biên.');
      lines.push('Gửi vị trí và giờ dự kiến để xác nhận khả năng giao và phí từng lượt.');
    } else {
      const start = field('start'), end = field('end');
      if (start && end && start.value && end.value && end.value <= start.value) {
        result.value = '';
        status.textContent = en ? 'Return must be after pickup.' : 'Giờ trả phải sau giờ nhận.';
        return;
      }
      for (const input of form.querySelectorAll('[data-label]')) {
        const v = input.value.trim();
        lines.push(input.dataset.label + ': ' + (v ? (input.type === 'datetime-local' ? fmt(v) : v) : '…'));
      }
    }
    result.value = lines.join('\n');
  }
  form.addEventListener('input', e => {
    if (e.target === result) return;
    if (mode === 'price' && ['unit','bike'].includes(e.target.name)) {
      field('rate').value = value('unit') === 'day' ? value('bike') : '';
    }
    update();
  });
  form.addEventListener('submit', e => e.preventDefault());
  form.querySelector('[data-copy]').addEventListener('click', async () => {
    if (!form.reportValidity() || !result.value.trim()) return;
    result.select();
    try {
      await navigator.clipboard.writeText(result.value);
      status.textContent = en ? 'Copied. Paste in Zalo and check before sending.' : 'Đã sao chép. Dán vào Zalo và kiểm tra lại trước khi gửi.';
    } catch {
      status.textContent = en ? 'Select and copy the text manually.' : 'Chọn nội dung rồi sao chép thủ công.';
    }
  });
  update();
})();
