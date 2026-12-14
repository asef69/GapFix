import { Card } from "@/components/ui/Card";
import { LinkButton } from "@/components/ui/Button";

const STEPS = [
  {
    title: "Finish with AI",
    body: "Do your homework however your course allows. Add your own textbook chapters and notes so GapFix can use them.",
  },
  {
    title: "Prove it yourself",
    body: "Take a short closed-book check on fresh questions. Rate how sure you are before each answer.",
  },
  {
    title: "Fix the gap",
    body: "See which topics are cleared and which need work, then open the exact page in your own book and retest.",
  },
];

export default function Home() {
  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-16">
      <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
        AI can help you finish your homework.{" "}
        <span className="text-primary">
          GapFix checks whether you actually learned it.
        </span>
      </h1>
      <p className="mt-6 text-lg text-muted">
        When a topic hasn&apos;t stuck yet, GapFix points you to the right page
        in your own books, then lets you retest and see your progress.
      </p>

      <div className="mt-8">
        <LinkButton href="/topics" size="lg">
          Start
        </LinkButton>
      </div>

      <ol className="mt-14 grid gap-4 sm:grid-cols-3">
        {STEPS.map((step, i) => (
          <li key={step.title}>
            <Card className="h-full">
              <p className="text-sm font-semibold text-primary">Step {i + 1}</p>
              <h2 className="mt-1 text-lg font-semibold">{step.title}</h2>
              <p className="mt-2 text-muted">{step.body}</p>
            </Card>
          </li>
        ))}
      </ol>
    </div>
  );
}
