// Управление раскрытием аккордеона
function toggleAccordion(id) {
    const content = document.getElementById(`content-${id}`);
    const arrow = document.getElementById(`arrow-${id}`);
    const isActive = content.classList.contains('active');

    // Закрываем остальные вкладки для чистоты интерфейса
    document.querySelectorAll('.accordion-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.accordion-header span[id^="arrow"]').forEach(el => el.innerText = '▼');

    // Открываем текущую вкладку при клике
    if (!isActive) {
        content.classList.add('active');
        arrow.innerText = '▲';
        
        // Перерисовываем MathJax ТОЛЬКО для открытого блока с формулой
        if (window.MathJax && typeof MathJax.typesetPromise === 'function') {
            const mathDisplay = content.querySelector('.math-display');
            if (mathDisplay) {
                MathJax.typesetPromise([mathDisplay]).catch(err => console.log('MathJax error:', err));
            }
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const accordionContainer = document.getElementById('steps-accordion');
    const stepsData = window.stepsData || [];

    console.log("[DEBUG FRONT] Получены шаги для отрисовки:", stepsData);

    if (!stepsData || stepsData.length === 0) {
        accordionContainer.innerHTML = '<p style="color: #64748b; font-style: italic;">Доступных шагов решения не найдено.</p>';
        return;
    }

    accordionContainer.innerHTML = ''; // Очищаем контейнер перед рендером

    stepsData.forEach(step => {
        const item = document.createElement('div');
        item.className = 'accordion-item';

        // 1. Безопасно очищаем строки от лишних знаков доллара, если они прилетели с бэка
        // Внимание: маппинг полей DTO. У вас в SolutionBranchDto поля называются:
        // step_description и next_node (внутри которого expression_str)
        let rawDesc = step.step_description || "";
        let rawExpr = (step.next_node && step.next_node.expression_str) || "";

        let cleanDesc = String(rawDesc).replace(/\$/g, '');
        let cleanExpr = String(rawExpr).replace(/\$/g, '');

        // 2. Генерируем HTML. 
        // Добавляем класс 'tex2jax_ignore', чтобы MathJax не пытался парсить русский текст описания.
        item.innerHTML = `
            <div class="accordion-header" onclick="toggleAccordion(${step.id})">
                <span class="strategy-title">${step.formula_name}</span>
                <span id="arrow-${step.id}" style="color: #94a3b8;">▼</span>
            </div>
            <div id="content-${step.id}" class="accordion-content">
                <div class="step-desc tex2jax_ignore">
                    <strong>Преобразование:</strong> ${cleanDesc}
                </div>
                
                <div class="section-title">Результат шага</div>
                <div class="math-display">
                    \\[${cleanExpr}\\]
                </div>
            </div>
        `;

        accordionContainer.appendChild(item);
    });

    // Первичный запуск MathJax только для заголовков или уже открытых элементов (если есть)
    // Но глобально мы игнорируем step-desc, чтобы текст не слипался
    if (window.MathJax && typeof MathJax.typesetPromise === 'function') {
        const displays = accordionContainer.querySelectorAll('.math-display');
        MathJax.typesetPromise(Array.from(displays)).catch(err => console.log('MathJax error:', err));
    }
});