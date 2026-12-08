import unittest
from io import StringIO

from rich.console import Console
from rich.syntax import Syntax

from lchat_math import cell_width, display_math, render_math_in_markdown, unicode_math


class MathTests(unittest.TestCase):
    def test_quadratic_formula(self):
        source = r'x = \frac{-b \pm \sqrt{b^{2} - 4ac}}{2a}'
        result = display_math(source)
        self.assertIn('√(b² - 4ac)', result)
        self.assertIn('±', result)
        self.assertIn('2a', result)
        self.assertIn('─', result)
        self.assertNotIn('\\frac', result)
        self.assertNotIn('\\sqrt', result)

    def test_cjk_fraction_alignment_and_no_indent_guides(self):
        source = r'\text{산란 강도} \propto \frac{1}{\lambda^4}'
        lines = display_math(source).splitlines()
        bar_column = cell_width(lines[1].split('─')[0])
        self.assertEqual(cell_width(lines[0].split('1')[0]), bar_column)
        self.assertEqual(cell_width(lines[2].split('λ')[0]), bar_column)
        markdown = render_math_in_markdown(r'\[' + source + r'\]')
        code = markdown.split('```lchat-math\n', 1)[1].split('\n```', 1)[0]
        output = StringIO()
        Console(file=output, width=80, force_terminal=False).print(Syntax(code, 'text', indent_guides=True))
        self.assertNotIn('│', output.getvalue())
        self.assertIn('λ⁴', output.getvalue())

    def test_boxed_quadratic_formula(self):
        formula = r'\boxed{x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}}'
        for source in (formula, r'\[' + formula + r'\]', '$$' + formula + '$$'):
            result = render_math_in_markdown(source)
            self.assertIn('┌', result)
            self.assertIn('┘', result)
            self.assertIn('√(b² - 4ac)', result)
            self.assertIn('±', result)
            self.assertIn('2a', result)
            self.assertNotIn(r'\boxed', result)
        self.assertEqual(render_math_in_markdown('`' + formula + '`'), '`' + formula + '`')
        self.assertEqual(render_math_in_markdown('```latex\n' + formula + '\n```'), '```latex\n' + formula + '\n```')
        self.assertIn('√(b² - 4ac)', render_math_in_markdown(r'\(' + formula + r'\)'))
        self.assertEqual(render_math_in_markdown(r'\boxed{x = \frac{1}{2}'), r'\boxed{x = \frac{1}{2}')

    def test_boxed_formula_with_suffix(self):
        source = r'\boxed{\alpha = \frac{1}{\sqrt{1 - v^2/c^2}}} \equiv \gamma'
        result = display_math(source)
        self.assertIn('┌', result)
        self.assertIn('┘', result)
        self.assertIn('≡ γ', result)
        self.assertIn('√(1 - v²/c²)', result)
        self.assertIn('≡ γ', render_math_in_markdown('$$' + source + '$$'))

    def test_common_delimiters_and_inline(self):
        for source in (r'\[x=\frac{1}{\sqrt{x}}\]', '$$x=\\frac{1}{\\sqrt{x}}$$', '\\[\nx=\\frac{1}{\\sqrt{x}}\n\\]'):
            result = render_math_in_markdown(source)
            self.assertIn('```lchat-math', result)
            self.assertIn('√x', result)
            self.assertIn('─', result)
        self.assertEqual(render_math_in_markdown(r'판별식 $b^2-4ac$ 와 \(x_1\)'), '판별식 b²-4ac 와 x₁')

    def test_raw_and_delimited_physics_expressions(self):
        source = r'1+\cos²θ, a \ll λ, d\Omega, (3σ_(R))/(16π) (1+\cos²θ)'
        expected = '1+cos²θ, a ≪ λ, dΩ, (3σ₍R₎)/(16π) (1+cos²θ)'
        self.assertEqual(render_math_in_markdown(source), expected)
        delimited = r'\(1+\cos^2\theta, a \ll \lambda, d\Omega, \frac{3\sigma_{R}}{16\pi}\)'
        self.assertEqual(render_math_in_markdown(delimited), '1+cos²θ, a ≪ λ, dΩ, (3σ₍R₎)/(16π)')
        self.assertEqual(render_math_in_markdown(r'`\cos²θ` 와 \cos²θ'), '`\\cos²θ` 와 cos²θ')
        self.assertEqual(render_math_in_markdown(r'\cosmic \unknown \\cos'), r'\cosmic \unknown \\cos')

    def test_tau_in_physics_expression(self):
        source = r'I₍sc₎ = q · G · \tau · A'
        expected = 'I₍sc₎ = q · G · τ · A'
        self.assertEqual(render_math_in_markdown(source), expected)
        self.assertEqual(render_math_in_markdown('$' + source + '$'), expected)
        self.assertEqual(render_math_in_markdown('`' + source + '`'), '`' + source + '`')
        self.assertEqual(render_math_in_markdown(r'\taurus'), r'\taurus')

    def test_photoelectric_symbols(self):
        source = r'K₍\max₎ = hf - \Phi; 세기 \uparrow \Rightarrow 광전류 \uparrow'
        expected = 'K₍max₎ = hf - Φ; 세기 ↑ ⇒ 광전류 ↑'
        self.assertEqual(render_math_in_markdown(source), expected)
        self.assertEqual(render_math_in_markdown(r'\(K_{\max} = hf - \Phi\)'), 'Kₘₐₓ = hf - Φ')
        self.assertEqual(render_math_in_markdown(r'`\Phi \uparrow`'), r'`\Phi \uparrow`')
        self.assertEqual(render_math_in_markdown(r'\maximum \PhiExtra'), r'\maximum \PhiExtra')

    def test_relativity_symbols_and_vectors(self):
        source = r'\vec{p} = γ m\vec{v}; \cdots \checkmark G₍μ\nu₎ + \Lambda'
        expected = 'p⃗ = γ mv⃗; ⋯ ✓ G₍μν₎ + Λ'
        self.assertEqual(render_math_in_markdown(source), expected)
        self.assertEqual(render_math_in_markdown(r'\(\vec{p} + \nu\)'), 'p⃗ + ν')
        self.assertEqual(render_math_in_markdown(r'`\vec{p} \nu`'), r'`\vec{p} \nu`')
        self.assertEqual(render_math_in_markdown(r'\vec{p'), r'\vec{p')
        self.assertEqual(render_math_in_markdown(r'\numerator'), r'\numerator')

    def test_relativity_matrix_and_bold_commands(self):
        self.assertEqual(render_math_in_markdown(r"f'=γ\big(1-βcosθ\big)f"), "f'=γ(1-βcosθ)f")
        self.assertEqual(render_math_in_markdown(r'E=γ mc², \boldsymbol p=γ m\boldsymbol v'), 'E=γ mc², 𝐩=γ m𝐯')
        self.assertEqual(unicode_math(r'\boldsymbol{\alpha} + \bm{x}'), '𝛂 + 𝐱')
        self.assertEqual(render_math_in_markdown(r'\Longrightarrow \Longleftrightarrow'), '⟹ ⟺')
        matrix = r"\begin{pmatrix}ct'\\x'\end{pmatrix}"
        self.assertEqual(render_math_in_markdown(matrix), "(ct'; x')")
        self.assertEqual(unicode_math(r'\begin{pmatrix}a & b\\c & d\end{pmatrix}'), '(a, b; c, d)')
        self.assertIn('(a, b; c, d)', render_math_in_markdown(r'\[\begin{pmatrix}a & b\\c & d\end{pmatrix}\]'))
        self.assertEqual(render_math_in_markdown('`' + matrix + '`'), '`' + matrix + '`')
        self.assertEqual(unicode_math(r'\begin{unknown}x\end{unknown}'), r'\begin{unknown}x\end{unknown}')

    def test_unbraced_physics_math(self):
        self.assertEqual(unicode_math(r'\tfrac12 + \frac{3}4 + \frac 5{6}'), '(1)/(2) + (3)/(4) + (5)/(6)')
        self.assertEqual(unicode_math(r'\dot a + \ddot a + \bar h'), 'ȧ + ä + h̄')
        self.assertEqual(unicode_math(r'\mathcal L + \mathcal{F} + \Box'), 'ℒ + ℱ + □')
        source = r'∫ d⁴x(-\tfrac12∂_λ h_(μν)+\tfrac12∂_λ h)'
        self.assertEqual(render_math_in_markdown(source), r'∫ d⁴x(-(1)/(2)∂\_λ h\_(μν)+(1)/(2)∂\_λ h)')
        self.assertEqual(render_math_in_markdown(r'((\dot a)/(a))² + (\ddot a)/(a)'), '((ȧ)/(a))² + (ä)/(a)')
        self.assertEqual(render_math_in_markdown(r'\Box\bar h_(μν) + \mathcal Lₘ'), r'□h̄\_(μν) + ℒₘ')
        self.assertEqual(render_math_in_markdown(r'`\tfrac12 \dot a \Box`'), r'`\tfrac12 \dot a \Box`')
        self.assertEqual(unicode_math(r'\tfrac{1}'), r'\tfrac{1}')
        self.assertEqual(render_math_in_markdown(r'\dotproduct \Boxed'), r'\dotproduct \Boxed')

    def test_fraction_indices_and_relation_annotations(self):
        self.assertEqual(render_math_in_markdown('∝ a⁽-1/2⁾ 프리드만'), '∝ a^(-1/2) 프리드만')
        self.assertEqual(render_math_in_markdown(r'$a^{-1/2}$'), 'a^(-1/2)')
        self.assertEqual(render_math_in_markdown('d⁴x⏟₍S₍g₎₎+Sₘ'), r'd⁴x⏟\_(S\_(g))+Sₘ')
        self.assertEqual(render_math_in_markdown(r'T_(μν)'), r'T\_(μν)')
        self.assertEqual(render_math_in_markdown(r'\overset{\nabla^2\Phi=4\pi G\rho}='), '= [above: ∇²Φ=4π Gρ]')
        self.assertEqual(render_math_in_markdown(r'\stackrel{!}= -∂ᵢΦ'), '= [above: !] -∂ᵢΦ')
        self.assertEqual(unicode_math(r'\underset{n}{x}'), 'x [below: n]')
        self.assertEqual(render_math_in_markdown(r'`\overset{!}= a⁽-1/2⁾`'), r'`\overset{!}= a⁽-1/2⁾`')
        self.assertEqual(unicode_math(r'\overset{!}'), r'\overset{!}')

    def test_annotated_arrows_tags_and_legacy_roman_subscripts(self):
        self.assertEqual(render_math_in_markdown(r'g_(μν) \xrightarrow[ ∇ g=0, T=0 ] Γ'),
                         r'g\_(μν) ⟶ [below: ∇ g=0, T=0] Γ')
        self.assertEqual(render_math_in_markdown(r'\xrightarrow[ [∇,∇] ] R'), '⟶ [below: [∇,∇]] R')
        self.assertEqual(unicode_math(r'\xrightarrow[below]{above}'), '⟶ [above: above] [below: below]')
        self.assertEqual(render_math_in_markdown(r'\therefore ∇_λ R_(μν)=0 \tag{$\ast$}'),
                         r'∴ ∇\_λ R\_(μν)=0 (∗)')
        self.assertEqual(render_math_in_markdown(r'S₍\rm particle₎ + S₍\rm m₎'), r'S\_(particle) + S\_(m)')
        self.assertEqual(unicode_math(r'S₍\rm m₎'), 'Sₘ')
        self.assertEqual(render_math_in_markdown(r'`\xrightarrow[ [x] ] \tag{$\ast$}`'),
                         r'`\xrightarrow[ [x] ] \tag{$\ast$}`')
        self.assertEqual(unicode_math(r'\xrightarrow[unfinished'), r'\xrightarrow[unfinished')

    def test_legacy_roman_diag(self):
        source = r'ds²=-c²dt²+a²(t)dΣₖ² + T^μ_ν=\rm diag(-ρ c²,p,p,p):'
        self.assertEqual(render_math_in_markdown(source), r'ds²=-c²dt²+a²(t)dΣₖ² + T^μ\_ν=diag(-ρ c²,p,p,p):')
        self.assertEqual(unicode_math(r'T^\mu_\nu=\rm diag(-\rho c^2,p,p,p)'), 'T^μ_ν=diag(-ρ c²,p,p,p)')
        self.assertEqual(render_math_in_markdown(r'`\rm diag`'), r'`\rm diag`')
        self.assertEqual(render_math_in_markdown(r'\rms'), r'\rms')

    def test_pythagoras_norm_and_inner_product(self):
        source = r'\|u+v\|²=\|u\|²+\|v\|²+2\langle u,v\rangle (\langle u,v\rangle=0)'
        self.assertEqual(render_math_in_markdown(source), '‖u+v‖²=‖u‖²+‖v‖²+2⟨u,v⟩ (⟨u,v⟩=0)')
        self.assertEqual(unicode_math(r'\|u\|^2 + \langle u,v\rangle'), '‖u‖² + ⟨u,v⟩')
        self.assertEqual(render_math_in_markdown(r'c²=a²+b².  \blacksquare'), 'c²=a²+b².  ∎')
        self.assertEqual(render_math_in_markdown('`' + source + '`'), '`' + source + '`')
        self.assertEqual(render_math_in_markdown(r'\\|u\\| \langley'), r'\\|u\\| \langley')

    def test_underbrace(self):
        source = r"x' = γ(x₂ - x₁) - γ v \underbrace{(t_2 - t_1)}₌₀ = γ Δ x"
        self.assertEqual(render_math_in_markdown(source), "x' = γ(x₂ - x₁) - γ v (t₂ - t₁)⏟₌₀ = γ Δ x")
        self.assertEqual(render_math_in_markdown(r'\(\underbrace{x}_{0}\)'), 'x⏟₀')
        self.assertEqual(render_math_in_markdown(r'`\underbrace{x}`'), r'`\underbrace{x}`')
        self.assertEqual(render_math_in_markdown(r'\underbrace{x'), r'\underbrace{x')

    def test_four_vector_indices_and_implication(self):
        source = r'p = 0 \implies E = mc²; p⁽\⁾mu p₍\₎mu'
        expected = r'p = 0 ⇒ E = mc²; p^μ p\_μ'
        self.assertEqual(render_math_in_markdown(source), expected)
        self.assertEqual(render_math_in_markdown('$' + source + '$'), expected)
        self.assertEqual(render_math_in_markdown('`' + source + '`'), '`' + source + '`')
        self.assertEqual(render_math_in_markdown(r'p⁽\⁾muon'), r'p⁽\⁾muon')
        self.assertEqual(unicode_math(r'P^\mu = m_0 dx^\mu/d\tau'), 'P^μ = m₀ dx^μ/dτ')
        self.assertEqual(render_math_in_markdown(r'\(p_\mu p^\mu\)'), r'p\_μ p^μ')

    def test_minkowski_metric(self):
        source = r'\eta₍μν₎ dx⁽\⁾mu dx⁽\⁾nu'
        self.assertEqual(render_math_in_markdown(source), r'η\_(μν) dx^μ dx^ν')
        self.assertEqual(render_math_in_markdown(r'\(\eta_{\mu\nu}\)'), r'η\_(μν)')
        self.assertEqual(render_math_in_markdown(r'`\eta` \etalon'), r'`\eta` \etalon')

    def test_broader_latex_math_subset(self):
        cases = {
            r'\(\partial_t \psi = -i\hbar\nabla^2\psi\)': '∂ₜ ψ = -iℏ∇²ψ',
            r'\(x \in \mathbb{R},\ \forall x \geq 0\)': 'x ∈ ℝ, ∀ x ≥ 0',
            r'\(A \subseteq B \iff A \cap B = A\)': 'A ⊆ B ⇔ A ∩ B = A',
            r'\(\hat{x} + \dot{x} + \bar{x}\)': 'x̂ + ẋ + x̄',
            r'\(\left. x \right|_{0}^{1}\)': ' x |₀¹',
            r'\frac{a}{b} + \sqrt{x} + \mathbb{R}': '(a)/(b) + √x + ℝ',
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(render_math_in_markdown(source), expected)
        self.assertEqual(unicode_math(r'\mathbb{F}'), r'\mathbb{F}')
        self.assertEqual(render_math_in_markdown(r'`\hat{x} \mathbb{R}`'), r'`\hat{x} \mathbb{R}`')

    def test_multiple_fractions_use_one_line(self):
        source = r'\frac{a}{b} + \frac{c}{d}'
        self.assertEqual(display_math(source), '(a)/(b) + (c)/(d)')
        self.assertEqual(display_math(r'\frac{1}{\frac{a}{b}}'), '(1)/((a)/(b))')
        self.assertIn('(a)/(b) + (c)/(d)', display_math(r'\boxed{' + source + '}'))
        self.assertIn('─', display_math(r'\frac{a}{b}'))

    def test_unbraced_math_font_in_subscripts(self):
        self.assertEqual(unicode_math(r'S_{\mathrm m} + S_{\mathrm g}'), 'Sₘ + S₍g₎')
        self.assertEqual(unicode_math(r'S_{\mathrm{m}}'), 'Sₘ')
        self.assertEqual(unicode_math(r'\mathrm'), r'\mathrm')
        self.assertEqual(unicode_math(r'\mathrm{incomplete'), r'\mathrm{incomplete')
        self.assertNotIn(r'\mathrm', display_math(r'\frac{c^3}{16\pi G} + S_{\mathrm m}'))

    def test_code_and_unknown_commands_are_preserved(self):
        code = '```python\nprice = "$x$"\n```\n`$x$`'
        self.assertEqual(render_math_in_markdown(code), code)
        self.assertEqual(unicode_math(r'\unknown{x}'), r'\unknown{x}')
        self.assertIn(r'\unknown', unicode_math(r'\unknown{x}'))
        self.assertIn(r'\sqrt', unicode_math(r'\sqrt{incomplete'))
        self.assertEqual(render_math_in_markdown('가격 $10 및 $20'), '가격 $10 및 $20')
        self.assertEqual(display_math(r'\sqrt{\frac{1}{2}}'), '√((1)/(2))')

if __name__ == '__main__':
    unittest.main()
