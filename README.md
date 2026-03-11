This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.

## Skin Tone Hex Extractor

- Upload a face photo
- Server calls Replicate `fermatresearch/bisenet-faces` to get a face parsing mask
- Keep only the skin class and compute mean RGB from the original image
- Return hex (e.g. `#c48f76`) and show a swatch

### Setup

1) Configure Replicate API token

```bash
# .env.local
REPLICATE_API_TOKEN=YOUR_TOKEN_HERE
```

You can test your token works:

```bash
curl https://api.replicate.com/v1/account -H "Authorization: Bearer $REPLICATE_API_TOKEN"
```

2) Install dependencies and run

```bash
npm install
npm run dev
```

Open http://localhost:3000

### Notes

- Assumes the mask uses common face parsing IDs where `skin` is class id `1`. If your outputs differ, update `SKIN_CLASS_ID` in `src/app/api/skin/route.ts`.
- Processing is done server-side with `sharp`. Files are not persisted.
