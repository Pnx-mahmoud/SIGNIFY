/**
 * ASL Vector Visual Guide Library
 * Provides clean, crisp vector SVG illustrations and ghost silhouettes for ASL signs.
 */

const ASL_SIGN_SVGS = {
    // ================= STATIC SIGNS: ALPHABET =================
    "asl_a": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Palm & Wrist Base -->
                <path d="M70 200 L70 170 C60 150 55 120 60 90 L60 85 C60 70 75 70 78 85 L80 120" />
                <!-- Thumb upright alongside index finger -->
                <path d="M60 130 C45 110 40 85 45 65 C48 55 58 55 62 65 L70 95" fill="rgba(56, 189, 248, 0.3)" stroke="#38bdf8" stroke-width="4" />
                <!-- 4 Curled Fingers (Fist) -->
                <!-- Index -->
                <path d="M78 85 C82 72 98 72 100 85 L100 115 C100 125 85 125 80 115 Z" />
                <!-- Middle -->
                <path d="M100 85 C104 70 120 70 122 85 L122 115 C122 125 106 125 102 115 Z" />
                <!-- Ring -->
                <path d="M122 88 C126 74 142 74 144 88 L144 116 C144 126 128 126 124 116 Z" />
                <!-- Pinky -->
                <path d="M144 95 C147 84 162 84 164 95 L164 122 C164 135 146 135 144 122 Z" />
                <!-- Palm contour -->
                <path d="M164 122 C168 150 155 180 145 200 Z" />
            </g>
            <!-- Highlight Thumb Label -->
            <circle cx="53" cy="62" r="5" fill="#34d399" />
            <text x="15" y="45" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb Upright</text>
            <path d="M48 48 L53 58" stroke="#34d399" stroke-width="1.5" stroke-dasharray="2 2"/>
        </svg>
    `,

    "asl_b": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- 4 Extended Glued Fingers -->
                <!-- Index -->
                <path d="M70 120 L70 35 C70 20 86 20 86 35 L86 115" />
                <!-- Middle -->
                <path d="M86 115 L86 25 C86 10 102 10 102 25 L102 115" />
                <!-- Ring -->
                <path d="M102 115 L102 30 C102 15 118 15 118 30 L118 118" />
                <!-- Pinky -->
                <path d="M118 118 L118 45 C118 32 134 32 134 45 L134 130" />
                <!-- Palm & Wrist -->
                <path d="M134 130 C140 160 135 180 125 205 L75 205 C65 180 62 160 70 120" />
                <!-- Thumb Folded Across Palm -->
                <path d="M66 140 C60 125 65 115 80 120 L112 132 C120 135 118 148 108 146 L80 142 Z" fill="rgba(56, 189, 248, 0.3)" stroke="#38bdf8" stroke-width="3.5" />
            </g>
            <!-- Label Fingers Glued -->
            <path d="M72 15 L132 15" stroke="#34d399" stroke-width="2" stroke-linecap="round"/>
            <text x="65" y="10" fill="#34d399" font-size="10" font-weight="bold" font-family="sans-serif">Fingers Glued Tight</text>
        </svg>
    `,

    "asl_c": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Curved Fingers Upper Arc -->
                <path d="M60 140 C55 90 80 40 125 45 C145 47 155 60 150 72 C145 80 135 80 125 72 C95 70 80 100 80 140" />
                <!-- Curved Thumb Lower Arc -->
                <path d="M60 140 C55 170 70 190 100 190 C125 190 148 180 152 160 C154 150 142 145 135 152 C120 165 95 165 80 140" fill="rgba(56, 189, 248, 0.25)" />
                <!-- Wrist Base -->
                <path d="M50 205 C55 180 60 150 60 140" />
            </g>
            <!-- Open C Gap Marker -->
            <path d="M148 85 L148 145" stroke="#34d399" stroke-width="2" stroke-dasharray="3 3"/>
            <text x="155" y="118" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Open 'C'</text>
        </svg>
    `,

    "asl_d": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index Pointing Straight Up -->
                <path d="M78 120 L78 30 C78 16 94 16 94 30 L94 120" stroke="#34d399" stroke-width="4" />
                <!-- Circle Loop of Thumb touching middle, ring, pinky -->
                <path d="M94 110 C125 95 145 115 135 138 C125 155 95 155 80 145" />
                <path d="M65 140 C55 125 70 115 88 125 L118 135" fill="rgba(56, 189, 248, 0.3)" />
                <!-- Wrist Base -->
                <path d="M65 205 L65 160 C65 145 75 140 80 145 L90 160 L90 205" />
            </g>
            <text x="100" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Index ONLY</text>
        </svg>
    `,

    "asl_e": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Curled Fingers Knuckles Flat -->
                <path d="M70 110 L70 80 C70 65 140 65 140 80 L140 110" />
                <!-- Fingertips curled down into line -->
                <path d="M72 80 L72 105 L88 105 L88 80" />
                <path d="M88 80 L88 105 L105 105 L105 80" />
                <path d="M105 80 L105 105 L122 105 L122 80" />
                <path d="M122 80 L122 105 L138 105 L138 80" />
                <!-- Thumb Bent Underneath Tips -->
                <path d="M65 130 C60 115 70 108 90 108 L130 108 C138 108 138 120 125 122 L75 128 Z" fill="rgba(56, 189, 248, 0.35)" stroke="#34d399" stroke-width="3" />
                <!-- Wrist -->
                <path d="M65 205 L65 135 M140 135 L140 205" />
            </g>
            <text x="45" y="55" fill="#38bdf8" font-size="11" font-weight="bold" font-family="sans-serif">Tips rest on thumb</text>
        </svg>
    `,

    "asl_f": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- 3 Fingers Spread Upward -->
                <!-- Middle -->
                <path d="M96 115 L96 25 C96 10 112 10 112 25 L112 115" />
                <!-- Ring -->
                <path d="M112 115 L116 35 C116 20 132 20 132 35 L128 118" />
                <!-- Pinky -->
                <path d="M128 118 L138 50 C138 38 152 38 150 50 L140 130" />
                <!-- Index + Thumb Circle (OK Loop) -->
                <circle cx="78" cy="120" r="16" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <!-- Wrist -->
                <path d="M70 205 L70 145 M140 145 L140 205" />
            </g>
            <text x="45" y="150" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">OK Circle</text>
        </svg>
    `,

    "asl_l": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index Upright -->
                <path d="M80 130 L80 30 C80 15 96 15 96 30 L96 125" stroke="#34d399" stroke-width="4" />
                <!-- Thumb 90 Deg Horizontal Out -->
                <path d="M96 125 L165 125 C178 125 178 142 165 142 L96 142" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <!-- Middle, Ring, Pinky Curled -->
                <path d="M96 125 C105 105 125 105 125 125 L125 155 C125 165 105 165 96 155 Z" />
                <!-- Wrist -->
                <path d="M75 205 L75 140 M120 160 L120 205" />
            </g>
            <text x="110" y="85" fill="#34d399" font-size="12" font-weight="bold" font-family="sans-serif">90° Angle</text>
        </svg>
    `,

    "asl_v": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index Finger Angled Left -->
                <path d="M85 125 L65 35 C62 20 78 16 83 30 L98 120" stroke="#34d399" stroke-width="4" />
                <!-- Middle Finger Angled Right -->
                <path d="M98 120 L115 30 C120 16 136 20 133 35 L115 125" stroke="#34d399" stroke-width="4" />
                <!-- Thumb locking ring & pinky -->
                <path d="M75 140 C65 125 80 120 100 128 L115 135" />
                <path d="M115 125 C128 135 128 155 115 165 L85 165 Z" />
                <!-- Wrist -->
                <path d="M75 205 L75 155 M125 165 L125 205" />
            </g>
            <text x="88" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">'V' Gap</text>
        </svg>
    `,

    "asl_y": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Extended Thumb Left -->
                <path d="M78 125 L35 95 C22 88 15 102 26 112 L70 145" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <!-- Extended Pinky Right -->
                <path d="M125 125 L168 95 C180 88 188 102 176 112 L135 145" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <!-- Middle 3 Fingers Curled -->
                <path d="M78 125 C75 100 128 100 125 125 L125 155 L78 155 Z" />
                <!-- Wrist -->
                <path d="M75 205 L75 160 M130 160 L130 205" />
            </g>
            <text x="68" y="80" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Shaka Shape</text>
        </svg>
    `,

    "asl_g": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="50" y="80" width="50" height="70" rx="12" />
                <path d="M60 150 L60 205 M90 150 L90 205" />
                <path d="M100 90 L165 90 C175 90 175 105 165 105 L100 105" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <path d="M100 120 L155 120 C165 120 165 132 155 132 L100 132" stroke="#34d399" stroke-width="3.5" fill="rgba(52, 211, 153, 0.2)" />
            </g>
            <text x="35" y="45" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Index &amp; Thumb Point Sideways</text>
        </svg>
    `,

    "asl_h": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="45" y="75" width="55" height="75" rx="12" />
                <path d="M55 150 L55 205 M85 150 L85 205" />
                <path d="M100 85 L168 85 C178 85 178 100 168 100 L100 100" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <path d="M100 102 L168 102 C178 102 178 117 168 117 L100 117" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
            </g>
            <text x="30" y="45" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">2 Fingers Horizontal &amp; Touching</text>
        </svg>
    `,

    "asl_i": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="65" y="90" width="65" height="70" rx="14" />
                <path d="M60 115 C75 115 110 115 115 125" stroke="#38bdf8" stroke-width="3.5" />
                <path d="M75 160 L75 205 M120 160 L120 205" />
                <path d="M115 90 L115 28 C115 15 130 15 130 28 L130 95" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.25)" />
            </g>
            <text x="55" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Pinky Straight Up</text>
        </svg>
    `,

    "asl_w": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#34d399" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" fill="rgba(52, 211, 153, 0.15)">
                <path d="M70 120 L58 35 C55 20 72 18 76 32 L85 120" />
                <path d="M88 120 L98 22 C100 8 116 8 116 22 L112 120" />
                <path d="M115 120 L132 35 C136 20 152 24 148 38 L132 125" />
                <path d="M132 125 C145 135 140 155 125 155 L75 155" stroke="#38bdf8" />
                <path d="M75 205 L75 155 M132 155 L132 205" stroke="#38bdf8" />
            </g>
            <text x="45" y="10" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">3 Fingers in 'W' Spread</text>
        </svg>
    `,

    "asl_1": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index Pointing Straight Up -->
                <path d="M85 120 L85 28 C85 14 102 14 102 28 L102 120" stroke="#34d399" stroke-width="4" />
                <!-- Closed Fist Back of Hand -->
                <path d="M102 110 C125 110 135 125 135 140 L135 160 L75 160 L75 135 Z" />
                <!-- Wrist -->
                <path d="M75 205 L75 160 M135 160 L135 205" />
            </g>
            <text x="50" y="195" fill="#f59e0b" font-size="10" font-weight="bold" font-family="sans-serif">Palm Faces INWARD</text>
        </svg>
    `,

    "asl_2": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <path d="M85 125 L70 32 C68 18 84 14 88 28 L100 120" stroke="#34d399" stroke-width="4" />
                <path d="M100 120 L112 28 C116 14 132 18 130 32 L115 125" stroke="#34d399" stroke-width="4" />
                <path d="M115 125 C130 125 138 140 138 160 L70 160 L70 135 Z" />
                <path d="M70 205 L70 160 M138 160 L138 205" />
            </g>
            <text x="50" y="195" fill="#f59e0b" font-size="10" font-weight="bold" font-family="sans-serif">Palm Faces INWARD</text>
        </svg>
    `,

    "asl_3": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Thumb Out -->
                <path d="M75 130 L40 100 C28 92 20 106 32 116 L72 145" stroke="#34d399" stroke-width="4" fill="rgba(52, 211, 153, 0.2)" />
                <!-- Index Up -->
                <path d="M82 125 L82 28 C82 14 98 14 98 28 L98 120" stroke="#34d399" stroke-width="4" />
                <!-- Middle Up -->
                <path d="M98 120 L108 28 C108 14 124 14 124 28 L120 125" stroke="#34d399" stroke-width="4" />
                <!-- Ring & Pinky Curled -->
                <path d="M120 125 C135 130 135 155 120 165 L75 165 Z" />
                <path d="M75 205 L75 165 M130 165 L130 205" />
            </g>
            <text x="35" y="80" fill="#34d399" font-size="10" font-weight="bold" font-family="sans-serif">+ Uses Thumb!</text>
        </svg>
    `,

    "asl_4": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#34d399" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" fill="rgba(52, 211, 153, 0.15)">
                <!-- 4 fingers spread: Index, Middle, Ring, Pinky -->
                <path d="M68 125 L50 35 C46 22 62 18 66 32 L78 120" />
                <path d="M80 120 L86 24 C88 10 104 10 104 24 L100 120" />
                <path d="M102 120 L118 28 C122 14 138 16 136 30 L122 125" />
                <path d="M124 125 L150 45 C158 32 172 42 164 54 L142 135" />
                <!-- Thumb folded across palm -->
                <path d="M68 135 C75 145 110 145 120 135" stroke="#38bdf8" stroke-width="4" />
                <!-- Wrist -->
                <path d="M68 205 L68 150 M142 150 L142 205" stroke="#38bdf8" />
            </g>
            <text x="45" y="195" fill="#f59e0b" font-size="10" font-weight="bold" font-family="sans-serif">4 Fingers Spread, Thumb In</text>
        </svg>
    `,

    "asl_5": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#34d399" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" fill="rgba(52, 211, 153, 0.15)">
                <!-- Thumb -->
                <path d="M68 140 L30 115 C18 108 12 122 22 130 L65 155" />
                <!-- Index -->
                <path d="M75 125 L65 32 C62 18 78 15 82 28 L92 120" />
                <!-- Middle -->
                <path d="M92 120 L100 20 C100 6 116 6 116 20 L112 120" />
                <!-- Ring -->
                <path d="M112 120 L128 30 C132 16 148 20 144 34 L128 125" />
                <!-- Pinky -->
                <path d="M128 125 L158 50 C168 38 180 50 170 62 L142 140" />
                <!-- Palm & Wrist -->
                <path d="M65 155 C70 175 68 190 68 205 M142 140 C140 175 138 190 138 205" stroke="#38bdf8" />
            </g>
            <text x="60" y="195" fill="#f59e0b" font-size="10" font-weight="bold" font-family="sans-serif">All 5 Spread Wide</text>
        </svg>
    `,

    // ================= DYNAMIC SIGNS: CONVERSATIONAL =================
    "asl_hello": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Head Reference Outline -->
            <circle cx="65" cy="80" r="35" stroke="#475569" stroke-width="2" stroke-dasharray="3 3" fill="none" />
            <!-- Hand at Temple -->
            <path d="M70 65 L95 45 C105 38 115 50 108 58 L85 80" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.2)" />
            <!-- Motion Arc Arrow -->
            <path d="M95 55 Q 135 45 165 75" class="motion-arrow-animated" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" fill="none" marker-end="url(#arrow)" />
            <polygon points="168,75 155,70 162,84" fill="#34d399" />
            <text x="80" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Temple ➔ Forward Arc</text>
        </svg>
    `,

    "asl_goodbye": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Open Hand -->
            <path d="M80 140 L70 60 C68 45 84 42 88 56 L94 135" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.2)" />
            <path d="M94 135 L102 48 C104 34 120 34 120 48 L116 135" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.2)" />
            <path d="M116 135 L130 55 C134 42 148 45 146 58 L134 140" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.2)" />
            <!-- Forearm -->
            <path d="M85 160 L85 205 M125 160 L125 205" stroke="#38bdf8" stroke-width="3" />
            <!-- Waving Oscillation Arrows -->
            <path d="M45 75 Q 30 90 45 105" class="motion-arrow-animated" stroke="#34d399" stroke-width="3" stroke-linecap="round" fill="none" />
            <polygon points="45,70 38,82 48,82" fill="#34d399" />
            <path d="M165 75 Q 180 90 165 105" class="motion-arrow-animated" stroke="#34d399" stroke-width="3" stroke-linecap="round" fill="none" />
            <polygon points="165,70 160,82 170,82" fill="#34d399" />
            <text x="45" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Wave Hand Side-to-Side</text>
        </svg>
    `,

    "asl_thank_you": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Head & Chin Reference -->
            <circle cx="55" cy="75" r="32" stroke="#475569" stroke-width="2" stroke-dasharray="3 3" fill="none" />
            <circle cx="70" cy="95" r="4" fill="#f59e0b" /> <!-- Chin point -->
            <!-- Hand at Chin -->
            <path d="M70 95 L95 85 C102 82 108 92 102 98 L80 110" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.2)" />
            <!-- Forward Sweep Arrow -->
            <path d="M95 95 Q 135 110 165 125" class="motion-arrow-animated" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" fill="none" />
            <polygon points="168,126 154,120 160,134" fill="#34d399" />
            <text x="60" y="155" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Chin ➔ Partner Sweep</text>
        </svg>
    `,

    "asl_please": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Torso / Chest outline -->
            <path d="M40 70 C40 50 160 50 160 70 L170 180 L30 180 Z" stroke="#475569" stroke-width="2" stroke-dasharray="3 3" fill="none" />
            <!-- Flat Palm on Chest -->
            <rect x="75" y="90" width="50" height="55" rx="10" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.25)" />
            <!-- Circular Arrow -->
            <path d="M100 75 A 35 35 0 1 1 90 76" class="motion-arrow-animated" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" fill="none" />
            <polygon points="90,76 96,65 104,75" fill="#34d399" />
            <text x="50" y="45" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Clockwise Circle on Chest</text>
        </svg>
    `,

    "asl_sorry": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Chest outline -->
            <path d="M40 70 C40 50 160 50 160 70 L170 180 L30 180 Z" stroke="#475569" stroke-width="2" stroke-dasharray="3 3" fill="none" />
            <!-- Closed Fist on Chest -->
            <circle cx="100" cy="115" r="24" stroke="#38bdf8" stroke-width="3.5" fill="rgba(56, 189, 248, 0.3)" />
            <!-- Circular Arrow -->
            <path d="M100 78 A 38 38 0 1 1 88 80" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round" fill="none" />
            <polygon points="88,80 94,69 102,79" fill="#f59e0b" />
            <text x="45" y="45" fill="#f59e0b" font-size="11" font-weight="bold" font-family="sans-serif">Closed Fist Circle on Chest</text>
        </svg>
    `,

    "asl_yes": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Fist Handshape -->
            <circle cx="100" cy="100" r="28" stroke="#38bdf8" stroke-width="3.5" fill="rgba(56, 189, 248, 0.25)" />
            <!-- Forearm -->
            <path d="M90 128 L90 190 M110 128 L110 190" stroke="#38bdf8" stroke-width="3" />
            <!-- Vertical Nodding Arrows -->
            <path d="M145 80 L145 125" class="motion-arrow-animated" stroke="#34d399" stroke-width="3" stroke-linecap="round" />
            <polygon points="145,75 140,86 150,86" fill="#34d399" />
            <polygon points="145,130 140,119 150,119" fill="#34d399" />
            <text x="50" y="50" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Nod Fist from Wrist (2-3x)</text>
        </svg>
    `,

    "asl_no": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Index + Middle Finger Top -->
            <path d="M50 85 L120 85" stroke="#38bdf8" stroke-width="5" stroke-linecap="round" />
            <!-- Thumb Below -->
            <path d="M50 135 L120 135" stroke="#38bdf8" stroke-width="5" stroke-linecap="round" />
            <!-- Snap Down Arrow -->
            <path d="M110 92 L110 125" class="motion-arrow-animated" stroke="#ef4444" stroke-width="3.5" stroke-linecap="round" />
            <polygon points="110,128 105,116 115,116" fill="#ef4444" />
            <text x="35" y="45" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Snap 2 Fingers Down on Thumb</text>
        </svg>
    `,

    "asl_help": `
        <svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Base Flat Hand (Palm Up) -->
            <path d="M45 140 L155 140 C165 140 165 155 155 155 L45 155 Z" stroke="#38bdf8" stroke-width="3.5" fill="rgba(56, 189, 248, 0.25)" />
            <!-- Dominant Fist Resting on Top with Thumbs Up -->
            <circle cx="100" cy="115" r="20" stroke="#38bdf8" stroke-width="3" fill="rgba(56, 189, 248, 0.3)" />
            <path d="M100 95 L100 70 C100 62 110 62 110 70 L110 95" stroke="#34d399" stroke-width="4" stroke-linecap="round" />
            <!-- Lift Arrow -->
            <path d="M165 140 L165 85" class="motion-arrow-animated" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            <polygon points="165,80 160,92 170,92" fill="#34d399" />
            <text x="50" y="40" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Lift Both Hands Up Together</text>
        </svg>
    `,

    "asl_j": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist with thumb holding 3 fingers -->
                <rect x="70" y="90" width="60" height="60" rx="15" />
                <path d="M65 110 C50 115 50 135 65 140 L85 135" />
                <!-- Pinky finger extended -->
                <path d="M125 90 L125 35 C125 22 140 22 140 35 L140 95" stroke="#34d399" stroke-width="4" />
                <!-- Wrist -->
                <path d="M75 150 L75 200 M125 150 L125 200" />
            </g>
            <!-- J Scoop Motion Arrow -->
            <path d="M135 45 C155 85 160 140 130 170 C100 195 65 175 60 145" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round" stroke-dasharray="4 2"/>
            <polygon points="55,145 68,140 64,152" fill="#f59e0b" />
            <text x="35" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Pinky scoops 'J' curve</text>
        </svg>`,

    "asl_k": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index Upright -->
                <path d="M80 110 L80 30 C80 18 95 18 95 30 L95 110" stroke="#34d399" stroke-width="3.5" />
                <!-- Middle Angled Forward -->
                <path d="M95 110 L125 50 C135 42 145 52 138 62 L105 115" stroke="#38bdf8" stroke-width="3.5" />
                <!-- Thumb resting between knuckles -->
                <path d="M65 135 C65 105 90 95 108 95 L108 115" stroke="#f59e0b" stroke-width="4" fill="rgba(245, 158, 11, 0.2)" />
                <!-- Ring & Pinky folded -->
                <rect x="95" y="115" width="40" height="40" rx="10" />
                <!-- Wrist -->
                <path d="M70 170 L70 205 M125 170 L125 205" />
            </g>
            <circle cx="108" cy="95" r="5" fill="#f59e0b" />
            <text x="45" y="20" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb on Middle Knuckle</text>
        </svg>`,

    "asl_m": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist base -->
                <rect x="60" y="80" width="85" height="75" rx="15" />
                <!-- 3 Fingers (Index, Middle, Ring) draped over thumb -->
                <path d="M68 80 L68 120 M88 80 L88 120 M108 80 L108 120 M128 80 L128 120" stroke="#38bdf8" stroke-width="3" />
                <!-- Thumb tip peeking out under pinky -->
                <circle cx="128" cy="125" r="7" fill="#34d399" stroke="#34d399" stroke-width="2" />
                <!-- Wrist -->
                <path d="M70 155 L70 205 M135 155 L135 205" />
            </g>
            <text x="35" y="30" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb under 3 Fingers</text>
            <path d="M128 115 L128 50" stroke="#34d399" stroke-width="1.5" stroke-dasharray="2 2" />
        </svg>`,

    "asl_n": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist base -->
                <rect x="65" y="80" width="80" height="75" rx="15" />
                <!-- 2 Fingers (Index, Middle) draped over thumb -->
                <path d="M72 80 L72 120 M95 80 L95 120 M120 80 L120 120" stroke="#38bdf8" stroke-width="3" />
                <!-- Thumb tip peeking under middle finger -->
                <circle cx="95" cy="125" r="7" fill="#34d399" stroke="#34d399" stroke-width="2" />
                <!-- Wrist -->
                <path d="M70 155 L70 205 M135 155 L135 205" />
            </g>
            <text x="35" y="30" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb under 2 Fingers</text>
            <path d="M95 115 L95 50" stroke="#34d399" stroke-width="1.5" stroke-dasharray="2 2" />
        </svg>`,

    "asl_o": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Outer O Ring -->
                <path d="M75 140 C60 100 80 50 115 50 C145 50 160 80 155 110 C150 140 130 165 105 165 C85 165 75 155 75 140 Z" stroke="#34d399" stroke-width="3.5" />
                <!-- Inner O Aperture -->
                <ellipse cx="115" cy="110" rx="20" ry="25" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5" />
                <!-- Wrist -->
                <path d="M65 180 L65 205 M120 180 L120 205" />
            </g>
            <text x="50" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Curved 'O' Circle Aperture</text>
        </svg>`,

    "asl_p": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Downward K Handshape -->
                <path d="M60 80 L60 140" stroke="#38bdf8" stroke-width="3" />
                <!-- Index Pointing Forward/Down -->
                <path d="M75 90 L130 110 C140 115 135 125 125 125 L75 110" stroke="#34d399" stroke-width="3.5" />
                <!-- Middle Pointing Straight Down -->
                <path d="M85 100 L95 170 C96 182 82 182 82 170 L75 115" stroke="#38bdf8" stroke-width="3.5" />
                <!-- Thumb on Middle Finger -->
                <path d="M60 85 C65 100 85 105 95 115" stroke="#f59e0b" stroke-width="4" />
                <!-- Wrist -->
                <path d="M40 70 L20 70 M40 100 L20 100" />
            </g>
            <text x="30" y="40" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">'K' Inverted Downward</text>
            <path d="M95 175 L95 195" stroke="#f59e0b" stroke-width="2" marker-end="url(#arrow)" />
        </svg>`,

    "asl_q": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Downward G Handshape -->
                <rect x="75" y="40" width="55" height="50" rx="10" />
                <!-- Index pointing straight down -->
                <path d="M90 90 L90 170 C90 180 102 180 102 170 L102 90" stroke="#34d399" stroke-width="3.5" />
                <!-- Thumb pointing down parallel -->
                <path d="M112 90 L112 155 C112 165 122 165 122 155 L122 90" stroke="#38bdf8" stroke-width="3.5" />
                <!-- Wrist -->
                <path d="M80 40 L80 15 M120 40 L120 15" />
            </g>
            <text x="35" y="200" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Index &amp; Thumb Downward</text>
        </svg>`,

    "asl_r": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist base -->
                <rect x="75" y="105" width="55" height="55" rx="12" />
                <!-- Crossed Index & Middle -->
                <path d="M85 105 L115 30 C118 20 105 18 100 28 L82 105" stroke="#34d399" stroke-width="3.5" />
                <path d="M105 105 L78 35 C74 25 87 20 92 30 L110 105" stroke="#38bdf8" stroke-width="3.5" />
                <!-- Thumb holding ring & pinky -->
                <path d="M65 125 C65 110 90 115 105 120" stroke="#f59e0b" stroke-width="3.5" />
                <!-- Wrist -->
                <path d="M80 160 L80 205 M120 160 L120 205" />
            </g>
            <text x="45" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Crossed Fingers (R)</text>
        </svg>`,

    "asl_s": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist -->
                <rect x="65" y="80" width="75" height="75" rx="15" />
                <path d="M72 80 L72 120 M92 80 L92 120 M112 80 L112 120 M132 80 L132 120" stroke="#38bdf8" stroke-width="2.5" />
                <!-- Thumb wrapped across FRONT of fingers -->
                <path d="M55 125 C55 95 85 95 135 105 C145 107 142 122 130 122 L75 120" fill="rgba(52, 211, 153, 0.25)" stroke="#34d399" stroke-width="4" />
                <!-- Wrist -->
                <path d="M75 155 L75 205 M130 155 L130 205" />
            </g>
            <text x="30" y="45" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb Across Front of Fist</text>
        </svg>`,

    "asl_t": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist -->
                <rect x="65" y="80" width="75" height="75" rx="15" />
                <!-- Thumb peeking between Index and Middle -->
                <path d="M55 125 C55 100 80 90 92 85" stroke="#f59e0b" stroke-width="3.5" />
                <circle cx="90" cy="85" r="7" fill="#34d399" stroke="#34d399" stroke-width="2" />
                <!-- Index curling over thumb -->
                <path d="M72 80 C72 65 92 65 102 78 L102 115" stroke="#38bdf8" stroke-width="3.5" />
                <!-- Wrist -->
                <path d="M75 155 L75 205 M130 155 L130 205" />
            </g>
            <text x="25" y="40" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb Between Index &amp; Middle</text>
        </svg>`,

    "asl_u": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index & Middle Glued Upright -->
                <path d="M82 110 L82 30 C82 18 97 18 97 30 L97 110" stroke="#34d399" stroke-width="3.5" />
                <path d="M97 110 L97 30 C97 18 112 18 112 30 L112 110" stroke="#34d399" stroke-width="3.5" />
                <!-- Ring & Pinky folded -->
                <rect x="75" y="110" width="55" height="50" rx="12" />
                <!-- Thumb across fingers -->
                <path d="M60 135 C65 118 85 120 110 125" stroke="#f59e0b" stroke-width="3.5" />
                <!-- Wrist -->
                <path d="M80 160 L80 205 M125 160 L125 205" />
            </g>
            <text x="40" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Index &amp; Middle Glued (U)</text>
        </svg>`,

    "asl_x": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist base -->
                <rect x="70" y="90" width="65" height="65" rx="12" />
                <!-- Hooked Index Finger -->
                <path d="M82 90 L82 55 C82 38 115 38 115 55 C115 65 105 70 95 65" stroke="#34d399" stroke-width="4" stroke-linecap="round" />
                <!-- Thumb against fist -->
                <path d="M60 120 C60 105 75 105 90 110" stroke="#f59e0b" stroke-width="3.5" />
                <!-- Wrist -->
                <path d="M75 155 L75 205 M130 155 L130 205" />
            </g>
            <text x="45" y="30" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Index Hooked Like 'X'</text>
        </svg>`,

    "asl_z": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist -->
                <rect x="70" y="100" width="60" height="60" rx="12" />
                <!-- Extended Index Finger -->
                <path d="M80 100 L80 35 C80 22 95 22 95 35 L95 100" stroke="#34d399" stroke-width="3.5" />
                <!-- Wrist -->
                <path d="M75 160 L75 205 M125 160 L125 205" />
            </g>
            <!-- Zig-zag Z path -->
            <path d="M50 45 L145 45 L55 115 L150 115" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="4 2"/>
            <polygon points="150,115 138,109 140,121" fill="#f59e0b" />
            <text x="45" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Trace 'Z' in the air</text>
        </svg>`,

    "asl_0": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Curved Fingers & Thumb Forming Oval '0' -->
                <path d="M75 135 C65 95 85 55 115 55 C145 55 160 85 155 115 C150 145 130 165 105 165 C85 165 75 150 75 135 Z" stroke="#34d399" stroke-width="3.5" />
                <ellipse cx="115" cy="112" rx="18" ry="26" fill="#0f172a" stroke="#38bdf8" stroke-width="2" />
                <path d="M65 175 L65 205 M120 175 L120 205" />
            </g>
            <text x="50" y="30" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Digit 0 (Oval Shape)</text>
        </svg>`,

    "asl_6": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index, Middle, Ring Extended Up -->
                <path d="M70 110 L70 30 C70 18 84 18 84 30 L84 110" stroke="#34d399" stroke-width="3" />
                <path d="M86 110 L86 25 C86 12 100 12 100 25 L100 110" stroke="#34d399" stroke-width="3" />
                <path d="M102 110 L102 30 C102 18 116 18 116 30 L116 110" stroke="#34d399" stroke-width="3" />
                <!-- Thumb touching Pinky tip (Contact) -->
                <path d="M60 135 C60 115 95 125 125 125" stroke="#f59e0b" stroke-width="3.5" />
                <path d="M130 110 C135 120 130 135 125 125" stroke="#f59e0b" stroke-width="3.5" />
                <circle cx="125" cy="125" r="6" fill="#f59e0b" />
                <!-- Palm & Wrist -->
                <rect x="65" y="110" width="65" height="50" rx="10" />
                <path d="M70 160 L70 205 M125 160 L125 205" />
            </g>
            <text x="35" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb touches Pinky (6)</text>
        </svg>`,

    "asl_7": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index, Middle, Pinky Extended Up -->
                <path d="M70 110 L70 30 C70 18 84 18 84 30 L84 110" stroke="#34d399" stroke-width="3" />
                <path d="M86 110 L86 25 C86 12 100 12 100 25 L100 110" stroke="#34d399" stroke-width="3" />
                <path d="M125 110 L125 40 C125 28 138 28 138 40 L138 110" stroke="#34d399" stroke-width="3" />
                <!-- Thumb touching Ring tip (Contact) -->
                <path d="M60 135 C60 115 90 120 110 120" stroke="#f59e0b" stroke-width="3.5" />
                <path d="M110 100 L110 120" stroke="#f59e0b" stroke-width="3.5" />
                <circle cx="110" cy="120" r="6" fill="#f59e0b" />
                <!-- Palm & Wrist -->
                <rect x="65" y="110" width="70" height="50" rx="10" />
                <path d="M70 160 L70 205 M130 160 L130 205" />
            </g>
            <text x="35" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb touches Ring (7)</text>
        </svg>`,

    "asl_8": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index, Ring, Pinky Extended Up -->
                <path d="M70 110 L70 30 C70 18 84 18 84 30 L84 110" stroke="#34d399" stroke-width="3" />
                <path d="M105 110 L105 30 C105 18 118 18 118 30 L118 110" stroke="#34d399" stroke-width="3" />
                <path d="M125 110 L125 40 C125 28 138 28 138 40 L138 110" stroke="#34d399" stroke-width="3" />
                <!-- Thumb touching Middle finger tip (Contact) -->
                <path d="M60 135 C60 115 80 120 95 120" stroke="#f59e0b" stroke-width="3.5" />
                <path d="M95 100 L95 120" stroke="#f59e0b" stroke-width="3.5" />
                <circle cx="95" cy="120" r="6" fill="#f59e0b" />
                <!-- Palm & Wrist -->
                <rect x="65" y="110" width="70" height="50" rx="10" />
                <path d="M70 160 L70 205 M130 160 L130 205" />
            </g>
            <text x="30" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb touches Middle (8)</text>
        </svg>`,

    "asl_9": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Middle, Ring, Pinky Extended Up (W shape) -->
                <path d="M90 110 L90 25 C90 12 104 12 104 25 L104 110" stroke="#34d399" stroke-width="3" />
                <path d="M106 110 L106 30 C106 18 120 18 120 30 L120 110" stroke="#34d399" stroke-width="3" />
                <path d="M122 110 L122 40 C122 28 136 28 136 40 L136 110" stroke="#34d399" stroke-width="3" />
                <!-- Thumb touching Index tip (O loop contact) -->
                <ellipse cx="78" cy="105" rx="14" ry="16" fill="#0f172a" stroke="#f59e0b" stroke-width="3" />
                <circle cx="78" cy="95" r="5" fill="#f59e0b" />
                <!-- Palm & Wrist -->
                <rect x="75" y="110" width="60" height="50" rx="10" />
                <path d="M80 160 L80 205 M130 160 L130 205" />
            </g>
            <text x="35" y="15" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thumb touches Index (9)</text>
        </svg>`,

    "asl_10": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Fist with thumb up (A-fist) -->
                <rect x="70" y="90" width="60" height="60" rx="15" />
                <path d="M80 90 L80 35 C80 20 95 20 95 35 L95 90" stroke="#34d399" stroke-width="4" />
                <path d="M75 150 L75 200 M125 150 L125 200" />
            </g>
            <!-- Wiggle / twist arrows -->
            <path d="M65 40 C75 30 100 30 110 40" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
            <path d="M110 40 L102 35 M110 40 L102 48" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
            <text x="45" y="18" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Twist / Wiggle Thumb (10)</text>
        </svg>`,

    "asl_11": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="70" y="85" width="60" height="65" rx="15" />
                <path d="M85 85 L85 30 C85 18 98 18 98 30 L98 85" stroke="#34d399" stroke-width="3.5" />
                <path d="M75 150 L75 200 M125 150 L125 200" />
            </g>
            <!-- Flick upward arrows -->
            <path d="M110 50 L110 25" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
            <polygon points="110,20 105,30 115,30" fill="#f59e0b" />
            <text x="35" y="18" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Flick Index Up 2x (11)</text>
        </svg>`,

    "asl_12": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="70" y="85" width="60" height="65" rx="15" />
                <path d="M80 85 L80 30 C80 18 92 18 92 30 L92 85" stroke="#34d399" stroke-width="3" />
                <path d="M96 85 L96 30 C96 18 108 18 108 30 L108 85" stroke="#34d399" stroke-width="3" />
                <path d="M75 150 L75 200 M125 150 L125 200" />
            </g>
            <!-- Flick 2 fingers upward -->
            <path d="M125 50 L125 25" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
            <polygon points="125,20 120,30 130,30" fill="#f59e0b" />
            <text x="30" y="18" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Flick 2 Fingers Up 2x (12)</text>
        </svg>`,

    "asl_15": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- 4 fingers bending towards palm -->
                <path d="M70 120 L70 50 C70 38 130 38 130 50 L130 120" stroke="#34d399" stroke-width="3.5" />
                <path d="M85 50 L85 100 M100 50 L100 100 M115 50 L115 100" stroke="#38bdf8" stroke-width="2.5" />
                <path d="M55 140 C55 125 70 125 80 130" stroke="#f59e0b" stroke-width="3.5" />
                <path d="M75 150 L75 205 M125 150 L125 205" />
            </g>
            <path d="M145 60 C155 75 155 95 145 110" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
            <polygon points="145,115 140,105 150,105" fill="#f59e0b" />
            <text x="35" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Bend 4 Fingers Inward (15)</text>
        </svg>`,

    "asl_20": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Index and Thumb pinching (beak tap) -->
                <rect x="80" y="100" width="55" height="55" rx="12" />
                <path d="M80 100 L125 75 C135 70 145 80 135 90 L100 105" stroke="#34d399" stroke-width="3.5" />
                <path d="M70 125 C75 105 115 100 135 90" stroke="#f59e0b" stroke-width="3.5" />
                <circle cx="135" cy="90" r="5" fill="#f59e0b" />
                <path d="M75 155 L75 205 M130 155 L130 205" />
            </g>
            <path d="M145 75 L145 100" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
            <text x="35" y="30" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Pinch Beak Tap 2x (20)</text>
        </svg>`,

    "asl_25": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- 5 Open hand with middle finger fluttering -->
                <path d="M60 125 L50 85 M70 120 L65 35 M90 120 L90 55 M110 120 L115 35 M130 120 L140 50" stroke="#38bdf8" stroke-width="3" />
                <path d="M90 55 L90 85" stroke="#34d399" stroke-width="4" />
                <rect x="65" y="120" width="70" height="45" rx="10" />
                <path d="M70 165 L70 205 M130 165 L130 205" />
            </g>
            <path d="M90 35 L90 55" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
            <text x="30" y="20" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Flutter Middle Finger (25)</text>
        </svg>`,

    "asl_30": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- '3' Handshape closing into '0' -->
                <path d="M50 110 L40 65 M70 110 L70 30 M95 110 L95 30" stroke="#38bdf8" stroke-width="3" />
                <ellipse cx="145" cy="80" rx="15" ry="22" stroke="#34d399" stroke-width="3" fill="#0f172a" />
                <path d="M100 80 L125 80" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
                <polygon points="128,80 120,75 120,85" fill="#f59e0b" />
                <rect x="55" y="110" width="55" height="50" rx="10" />
                <path d="M65 160 L65 205 M105 160 L105 205" />
            </g>
            <text x="45" y="20" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '3' then '0' (30)</text>
        </svg>`,

    "asl_50": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- '5' Open hand transitioning to '0' -->
                <path d="M40 80 L30 50 M50 80 L45 25 M65 80 L65 20 M80 80 L85 25 M95 80 L105 40" stroke="#38bdf8" stroke-width="2.5" />
                <ellipse cx="150" cy="80" rx="16" ry="24" stroke="#34d399" stroke-width="3" fill="#0f172a" />
                <path d="M105 80 L128 80" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
                <polygon points="132,80 124,75 124,85" fill="#f59e0b" />
                <rect x="40" y="80" width="55" height="45" rx="8" />
                <path d="M50 125 L50 170 M90 125 L90 170" />
            </g>
            <text x="45" y="195" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '5' then '0' (50)</text>
        </svg>`,

    "asl_99": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Double 9 slide -->
                <ellipse cx="65" cy="85" rx="12" ry="14" stroke="#38bdf8" stroke-width="3" />
                <path d="M75 75 L80 30 M88 75 L95 35 M98 78 L108 45" stroke="#38bdf8" stroke-width="2.5" />
                <ellipse cx="135" cy="85" rx="12" ry="14" stroke="#34d399" stroke-width="3" />
                <path d="M145 75 L150 30 M158 75 L165 35 M168 78 L178 45" stroke="#34d399" stroke-width="2.5" />
                <!-- Slide arrow -->
                <path d="M85 130 L125 130" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round"/>
                <polygon points="130,130 120,124 120,136" fill="#f59e0b" />
            </g>
            <text x="35" y="175" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '9' and slide outward '9' (99)</text>
        </svg>`,

    "asl_numbers_10_99": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="30" y="60" width="50" height="60" rx="10" stroke="#38bdf8" />
                <text x="45" y="98" fill="#38bdf8" font-size="20" font-weight="bold">D1</text>
                <path d="M90 90 L115 90" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round"/>
                <polygon points="120,90 110,84 110,96" fill="#f59e0b" />
                <rect x="125" y="60" width="50" height="60" rx="10" stroke="#34d399" />
                <text x="140" y="98" fill="#34d399" font-size="20" font-weight="bold">D2</text>
            </g>
            <text x="25" y="165" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Tens Place -> Units Place Flow</text>
        </svg>`,

    "asl_100": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Sign '1' transitioning into 'C' -->
                <path d="M50 110 L50 40 C50 28 65 28 65 40 L65 110" stroke="#38bdf8" stroke-width="3.5" />
                <path d="M80 80 L105 80" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
                <polygon points="110,80 100,74 100,86" fill="#f59e0b" />
                <!-- 'C' handshape -->
                <path d="M125 110 C120 70 140 45 165 48 C175 50 175 65 165 65 C150 65 140 85 140 110 C140 130 150 145 165 145 C175 145 175 160 165 162 C140 165 120 140 125 110 Z" stroke="#34d399" stroke-width="3.5" />
            </g>
            <text x="45" y="20" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '1' then 'C' Handshape</text>
        </svg>`,

    "asl_101": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="105" fill="#38bdf8" font-size="22" font-weight="bold">1</text>
                <text x="85" y="105" fill="#f59e0b" font-size="22" font-weight="bold">C</text>
                <text x="145" y="105" fill="#34d399" font-size="22" font-weight="bold">1</text>
                <path d="M50 100 L75 100 M110 100 L135 100" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
            </g>
            <text x="35" y="155" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sequence: 1 -> C -> 1 (101)</text>
        </svg>`,

    "asl_125": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="105" fill="#38bdf8" font-size="22" font-weight="bold">1</text>
                <text x="75" y="105" fill="#f59e0b" font-size="22" font-weight="bold">C</text>
                <text x="125" y="105" fill="#34d399" font-size="22" font-weight="bold">25</text>
                <path d="M50 100 L68 100 M95 100 L115 100" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
            </g>
            <text x="30" y="155" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sequence: 1 -> C -> 25 (125)</text>
        </svg>`,

    "asl_200": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Sign '2' pulling back into 'C' -->
                <path d="M45 110 L45 40 M60 110 L60 40" stroke="#38bdf8" stroke-width="3.5" />
                <path d="M75 80 L105 80" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
                <polygon points="110,80 100,74 100,86" fill="#f59e0b" />
                <path d="M125 110 C120 70 140 45 165 48 C175 50 175 65 165 65 C150 65 140 85 140 110 C140 130 150 145 165 145 C175 145 175 160 165 162 C140 165 120 140 125 110 Z" stroke="#34d399" stroke-width="3.5" />
            </g>
            <text x="45" y="20" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '2' then 'C' Handshape</text>
        </svg>`,

    "asl_250": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="105" fill="#38bdf8" font-size="22" font-weight="bold">2</text>
                <text x="75" y="105" fill="#f59e0b" font-size="22" font-weight="bold">C</text>
                <text x="125" y="105" fill="#34d399" font-size="22" font-weight="bold">50</text>
                <path d="M50 100 L68 100 M95 100 L115 100" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
            </g>
            <text x="30" y="155" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sequence: 2 -> C -> 50 (250)</text>
        </svg>`,

    "asl_350": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="105" fill="#38bdf8" font-size="22" font-weight="bold">3</text>
                <text x="75" y="105" fill="#f59e0b" font-size="22" font-weight="bold">C</text>
                <text x="125" y="105" fill="#34d399" font-size="22" font-weight="bold">50</text>
                <path d="M50 100 L68 100 M95 100 L115 100" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
            </g>
            <text x="30" y="155" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sequence: 3 -> C -> 50 (350)</text>
        </svg>`,

    "asl_500": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <path d="M35 60 L28 40 M45 60 L40 25 M55 60 L55 20 M65 60 L70 25 M75 60 L82 40" stroke="#38bdf8" stroke-width="2.5" />
                <path d="M90 75 L115 75" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
                <polygon points="120,75 110,69 110,81" fill="#f59e0b" />
                <path d="M135 105 C130 65 150 40 175 43 C185 45 185 60 175 60 C160 60 150 80 150 105 C150 125 160 140 175 140 C185 140 185 155 175 157 C150 160 130 135 135 105 Z" stroke="#34d399" stroke-width="3.5" />
            </g>
            <text x="45" y="195" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '5' then 'C' Handshape (500)</text>
        </svg>`,

    "asl_999": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="105" fill="#38bdf8" font-size="22" font-weight="bold">9</text>
                <text x="75" y="105" fill="#f59e0b" font-size="22" font-weight="bold">C</text>
                <text x="125" y="105" fill="#34d399" font-size="22" font-weight="bold">99</text>
                <path d="M50 100 L68 100 M95 100 L115 100" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
            </g>
            <text x="30" y="155" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sequence: 9 -> C -> 99 (999)</text>
        </svg>`,

    "asl_hundreds_rules": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="25" y="65" width="55" height="55" rx="10" stroke="#38bdf8" />
                <text x="32" y="98" fill="#38bdf8" font-size="14" font-weight="bold">Digit 1-9</text>
                <path d="M85 92 L110 92" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3" stroke-linecap="round"/>
                <polygon points="115,92 105,86 105,98" fill="#f59e0b" />
                <rect x="120" y="65" width="55" height="55" rx="10" stroke="#34d399" />
                <text x="135" y="100" fill="#34d399" font-size="20" font-weight="bold">'C'</text>
            </g>
            <text x="30" y="160" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Rule: Digit Handshape + 'C' Suffix</text>
        </svg>`,

    "asl_1000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Non-dominant flat palm up -->
                <rect x="40" y="130" width="120" height="25" rx="6" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <!-- Dominant bent fingers tapping palm -->
                <path d="M100 60 L100 125" stroke="#34d399" stroke-width="4" stroke-linecap="round" />
                <polygon points="100,128 94,116 106,116" fill="#34d399" />
                <circle cx="100" cy="130" r="6" fill="#f59e0b" />
            </g>
            <text x="35" y="35" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '1' then Tap Palm (1,000)</text>
        </svg>`,

    "asl_1500": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="35" y="100" fill="#38bdf8" font-size="20" font-weight="bold">15</text>
                <path d="M70 95 L95 95" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
                <text x="105" y="100" fill="#34d399" font-size="20" font-weight="bold">HUNDRED</text>
            </g>
            <text x="35" y="150" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '15' + 'C' (15 Hundred)</text>
        </svg>`,

    "asl_2000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="40" y="130" width="120" height="25" rx="6" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <path d="M90 60 L90 125 M110 60 L110 125" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
                <circle cx="100" cy="130" r="7" fill="#f59e0b" />
            </g>
            <text x="35" y="35" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '2' then Tap Palm (2,000)</text>
        </svg>`,

    "asl_10000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="90" fill="#38bdf8" font-size="22" font-weight="bold">10</text>
                <path d="M65 85 L90 85" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
                <rect x="95" y="110" width="85" height="20" rx="5" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <path d="M135 60 L135 105" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            </g>
            <text x="30" y="165" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '10' + Palm Tap (10,000)</text>
        </svg>`,

    "asl_25000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="30" y="90" fill="#38bdf8" font-size="22" font-weight="bold">25</text>
                <path d="M65 85 L90 85" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
                <rect x="95" y="110" width="85" height="20" rx="5" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <path d="M135 60 L135 105" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            </g>
            <text x="30" y="165" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '25' + Palm Tap (25,000)</text>
        </svg>`,

    "asl_100000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="25" y="90" fill="#38bdf8" font-size="18" font-weight="bold">1-C</text>
                <path d="M65 85 L90 85" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
                <rect x="95" y="110" width="85" height="20" rx="5" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <path d="M135 60 L135 105" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            </g>
            <text x="25" y="165" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '100' + Palm Tap (100,000)</text>
        </svg>`,

    "asl_250000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="25" y="90" fill="#38bdf8" font-size="18" font-weight="bold">2-5-0</text>
                <path d="M75 85 L95 85" stroke="#f59e0b" stroke-width="2.5" stroke-linecap="round"/>
                <rect x="100" y="110" width="85" height="20" rx="5" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <path d="M140 60 L140 105" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            </g>
            <text x="25" y="165" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Sign '250' + Palm Tap (250,000)</text>
        </svg>`,

    "asl_1000000": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Non-dominant flat palm up -->
                <rect x="35" y="130" width="130" height="25" rx="6" stroke="#38bdf8" fill="rgba(56, 189, 248, 0.2)" />
                <!-- 2 Tap marks for Million -->
                <circle cx="75" cy="130" r="7" fill="#f59e0b" />
                <circle cx="125" cy="130" r="7" fill="#34d399" />
                <path d="M75 70 L75 120 M125 70 L125 120" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            </g>
            <text x="25" y="40" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Digit '1' + TWO Palm Taps (1,000,000)</text>
        </svg>`,

    "asl_place_units": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="120" y="50" width="55" height="70" rx="10" stroke="#34d399" stroke-width="3" fill="rgba(52, 211, 153, 0.15)" />
                <text x="135" y="92" fill="#34d399" font-size="24" font-weight="bold">1s</text>
                <rect x="50" y="60" width="45" height="55" rx="8" stroke="#64748b" stroke-dasharray="3 3" />
            </g>
            <text x="35" y="160" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Units Place (Rightmost Position)</text>
        </svg>`,

    "asl_place_tens": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="50" y="50" width="55" height="70" rx="10" stroke="#34d399" stroke-width="3" fill="rgba(52, 211, 153, 0.15)" />
                <text x="58" y="92" fill="#34d399" font-size="20" font-weight="bold">10s</text>
                <rect x="120" y="50" width="55" height="70" rx="10" stroke="#38bdf8" />
                <text x="132" y="92" fill="#38bdf8" font-size="20" font-weight="bold">1s</text>
                <path d="M108 85 L116 85" stroke="#f59e0b" stroke-width="2" />
            </g>
            <text x="45" y="160" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Tens Place Left-to-Right Flow</text>
        </svg>`,

    "asl_place_hundreds": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <rect x="25" y="50" width="45" height="65" rx="8" stroke="#34d399" fill="rgba(52, 211, 153, 0.15)" />
                <text x="28" y="90" fill="#34d399" font-size="16" font-weight="bold">100s</text>
                <rect x="80" y="50" width="45" height="65" rx="8" stroke="#38bdf8" />
                <text x="86" y="90" fill="#38bdf8" font-size="16" font-weight="bold">10s</text>
                <rect x="135" y="50" width="45" height="65" rx="8" stroke="#38bdf8" />
                <text x="145" y="90" fill="#38bdf8" font-size="16" font-weight="bold">1s</text>
            </g>
            <text x="35" y="160" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Hundreds Tier: Digit + 'C' Suffix</text>
        </svg>`,

    "asl_place_thousands": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <text x="35" y="85" fill="#38bdf8" font-size="28" font-weight="bold">1,000</text>
                <circle cx="50" cy="88" r="4" fill="#f59e0b" />
                <path d="M50 95 L50 130" stroke="#f59e0b" stroke-width="2" stroke-dasharray="2 2" />
                <text x="35" y="150" fill="#f59e0b" font-size="12" font-weight="bold">Comma = Single Palm Tap</text>
            </g>
            <text x="30" y="185" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thousands Separator: 1 Palm Tap</text>
        </svg>`,

    "asl_place_large": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Non-dominant flat palm base (facing up) -->
                <path d="M45 165 L155 165 C165 165 165 180 155 180 L45 180 Z" stroke="#38bdf8" stroke-width="3.5" fill="rgba(56, 189, 248, 0.25)" />
                <!-- Dominant Bent-B Hand above base palm -->
                <path d="M70 120 L70 70 C70 58 85 58 85 70 L85 110" />
                <path d="M85 110 L85 60 C85 48 100 48 100 60 L100 110" />
                <path d="M100 110 L100 65 C100 52 115 52 115 65 L115 115" />
                <path d="M115 115 L115 75 C115 65 128 65 128 75 L128 125" />
                <path d="M128 125 C132 145 122 155 100 155 L70 155 Z" />
            </g>
            <!-- Downward Tap Motion Arrows -->
            <path d="M100 40 L100 65" class="motion-arrow-animated" stroke="#34d399" stroke-width="3.5" stroke-linecap="round" />
            <polygon points="100,70 95,58 105,58" fill="#34d399" />
            <!-- Multi-tap ripple indicators -->
            <ellipse cx="100" cy="165" rx="22" ry="7" stroke="#f59e0b" stroke-width="2" stroke-dasharray="3 3" fill="none" />
            <ellipse cx="100" cy="165" rx="34" ry="11" stroke="#34d399" stroke-width="2" stroke-dasharray="4 4" fill="none" />
            <text x="25" y="25" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Thousands=1 Tap, Millions=2 Taps</text>
        </svg>`,

    "asl_zero_concept": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <!-- Wrist & Palm Base -->
                <path d="M75 195 L75 155 C70 140 68 120 72 95" />
                <!-- 4 Curled Fingers Arching Downward to Touch Thumb -->
                <path d="M72 95 C75 50 125 50 128 95" stroke="#38bdf8" stroke-width="3.5" />
                <!-- Finger Segments (Index, Middle, Ring, Pinky) -->
                <path d="M85 62 L85 105" />
                <path d="M98 58 L98 105" />
                <path d="M112 62 L112 108" />
                <!-- Thumb Arched Upward Meeting Fingertips in Narrow Oval -->
                <path d="M68 150 C55 130 55 105 75 95 L95 110 C108 118 108 125 95 125 L75 120" fill="rgba(56, 189, 248, 0.3)" stroke="#38bdf8" stroke-width="3.5" />
                <path d="M128 95 C132 135 125 170 120 195 Z" />
            </g>
            <!-- Narrow Oval Center Aperture -->
            <ellipse cx="100" cy="98" rx="12" ry="24" stroke="#34d399" stroke-width="2.5" stroke-dasharray="3 2" fill="none" />
            <circle cx="100" cy="74" r="4" fill="#34d399" />
            <circle cx="100" cy="122" r="4" fill="#34d399" />
            <text x="32" y="30" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">ASL Zero: Narrow Flattened Oval</text>
        </svg>`,

    "asl_ordinals": `<svg viewBox="0 0 200 220" class="w-full h-full" fill="none" xmlns="http://www.w3.org/2000/svg">
            <g stroke="#38bdf8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="rgba(14, 165, 233, 0.12)">
                <path d="M70 100 L70 40 C70 28 85 28 85 40 L85 100" stroke="#34d399" stroke-width="3.5" />
                <!-- Twist arrow -->
                <path d="M110 50 C125 65 125 85 110 100" class="motion-arrow-animated" stroke="#f59e0b" stroke-width="3.5" stroke-linecap="round"/>
                <polygon points="110,105 105,95 115,95" fill="#f59e0b" />
            </g>
            <text x="30" y="160" fill="#34d399" font-size="11" font-weight="bold" font-family="sans-serif">Twist Wrist Inward for 1st, 2nd, etc.</text>
        </svg>`,

};

window.ASL_SIGN_SVGS = ASL_SIGN_SVGS;
window.SIGN_SVGS = ASL_SIGN_SVGS;
