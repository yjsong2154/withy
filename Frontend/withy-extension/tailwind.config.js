/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./entrypoints/**/*.{ts,tsx}",
        "./components/**/*.{ts,tsx}",
    ],
    // Shadow DOM에서 preflight(CSS reset) 비활성화하여 스타일 충돌 방지
    corePlugins: {
        preflight: false,
    },
    theme: {
        extend: {
            animation: {
                'shimmer': 'shimmer 3s ease-in-out infinite',
            },
            keyframes: {
                shimmer: {
                    '0%': { backgroundPosition: '200% center' },
                    '50%': { backgroundPosition: '-200% center' },
                    '100%': { backgroundPosition: '200% center' },
                }
            }
        },
    },
    plugins: [],
}
