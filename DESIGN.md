# Caspian Daryn · Design system
Original regional education portal design, not a reproduction of another brand.

## Visual language
- Deep Caspian navy (#092c41), accessible teal (#086d73), warm gold (#f3cb79), soft mint-neutral background (#f4f7f6).
- Existing official logo and school photo retain their proportions. Use the existing Kazakh ornament sparingly on decorative surfaces, never over functional text. Retain the original Mangystau mountain silhouettes and Caspian waves (coast.svg, tide.svg) as non-interactive decorative layers in the hero, background and footer.
- IBM Plex Sans, locally hosted. Strong heading hierarchy, 16px body copy, restrained shadows, 10–25px corner radii.
- Navigation: white header, strong primary action, clearly selected language. The Kazakh, Russian and English sites use identical component patterns.

## Information structure
- Hero: retain the actual portal purpose and practice action; no invented achievement metrics.
- Quick access to pupil/teacher resources, calendar and results. Keep certificate-verification availability truthful.
- Calendar: scheduled dates, current/past/upcoming states, month navigation and explicit event counts from existing content. Prioritize the schedule before the news recap.
- Mobile: compact two-column header, large controls, single-column hero and agenda, two-column quick links. No horizontal scrolling.
- Prefer local assets, no additional tracking or remote dependencies. Honor reduced motion, visible focus and keyboard navigation.

## Data and safety
The site remains a public static portal. QR verification stays disabled until authorized infrastructure is configured. Practice certificates are not official. Do not place student records or staff access controls in the public repo. Preserve existing CSP, public build allowlist and quality tests.

## Implementation
assets/main.css contains shared structural and print styles. assets/mangystau.css contains this visual system. Keep all three locale pages synchronized. Preview in a separate branch; do not deploy without the owner's approval.
