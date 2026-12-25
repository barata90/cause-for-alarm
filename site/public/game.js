// Six mornings. One question at a time; the page works without this file too, it then shows all six with their answers.
const box = document.getElementById('game');
const rounds = [...box.querySelectorAll('.round')];
const end = box.querySelector('.end');
const stops = [...box.querySelectorAll('.trip li')];
const words = { call: 'call operations', check: 'check the data', leave: 'leave it' };
let at = 0;
let right = 0;

function show(i) {
  rounds.forEach((r, k) => (r.hidden = k !== i));
  end.hidden = i < rounds.length;
  stops.forEach((s, k) => s.classList.toggle('now', k === i));
  at = i;
}

function answer(round, choice) {
  const good = choice === round.dataset.answer;
  if (good) right += 1;
  round.querySelector('.choose').hidden = true;
  const verdict = round.querySelector('.verdict');
  verdict.hidden = false;
  verdict.querySelector('.you').textContent = good ? 'That was your answer too.' : `You chose to ${words[choice]}.`;
  const after = round.querySelector('.after');
  if (after) after.hidden = false;
  stops[at].classList.remove('now');
  stops[at].classList.add(good ? 'right' : 'wrong');
  stops[at].querySelector('span').textContent = `Morning ${at + 1}, ${good ? 'right' : 'not right'}`;
  verdict.focus({ preventScroll: true });
}

function reset() {
  right = 0;
  for (const r of rounds) {
    r.querySelector('.choose').hidden = false;
    r.querySelector('.verdict').hidden = true;
    const after = r.querySelector('.after');
    if (after) after.hidden = true;
  }
  stops.forEach((s) => s.classList.remove('right', 'wrong'));
  show(0);
}

box.addEventListener('click', (e) => {
  const button = e.target.closest('button');
  if (!button) return;
  if (button.dataset.choice) return answer(rounds[at], button.dataset.choice);
  if (button.classList.contains('again')) reset();
  if (button.classList.contains('next')) {
    show(at + 1);
    if (at === rounds.length) {
      const text = right === 6 ? 'Six of six.' : `You got ${right} of 6.`;
      end.querySelector('.result').textContent = text;
      end.focus({ preventScroll: true });
    }
  }
  if (box.getBoundingClientRect().top < 0) box.scrollIntoView({ block: 'start' });
});
