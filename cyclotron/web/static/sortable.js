/* Sortable tables (ACT-RIDE-004, G52), on the WAI-ARIA sortable table pattern: every table marked data-sortable gets
   a button in each column header; pressing it sorts the rows by that column, ascending first, then descending, and
   the header carries aria-sort while it is the sorted column. Cells hold their raw value in data-sort (seconds,
   watts, % FTP, bpm), so sorting never reads the shown text; a header marked data-sort-type="text" sorts as text.
   Blank values go last either way. The header marked data-sort-default starts as the sorted column, ascending,
   which is the order the page sends. Without this script the table shows as sent. */
(function () {
  'use strict';

  function setUp(table) {
    const headers = Array.from(table.tHead.rows[0].cells);
    const body = table.tBodies[0];
    headers.forEach((th, column) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'sort';
      button.append(...th.childNodes);
      const arrow = document.createElement('span');
      arrow.className = 'sort-arrow';
      arrow.setAttribute('aria-hidden', 'true');
      button.insertBefore(arrow, button.childNodes[1] || null); // after the column's name, before its unit
      th.appendChild(button);
      if (th.hasAttribute('data-sort-default')) th.setAttribute('aria-sort', 'ascending');
      button.addEventListener('click', () => {
        const up = th.getAttribute('aria-sort') !== 'ascending';
        headers.forEach((h) => h.removeAttribute('aria-sort'));
        th.setAttribute('aria-sort', up ? 'ascending' : 'descending');
        const text = th.dataset.sortType === 'text';
        const rows = Array.from(body.rows);
        const value = (row) => row.cells[column].dataset.sort;
        rows.sort((a, b) => {
          const x = value(a), y = value(b);
          if (x === '' || y === '') return (x === '') - (y === ''); // blanks last
          const order = text ? x.localeCompare(y) : Number(x) - Number(y);
          return up ? order : -order;
        });
        body.append(...rows);
      });
    });
  }

  document.querySelectorAll('table[data-sortable]').forEach(setUp);
})();
