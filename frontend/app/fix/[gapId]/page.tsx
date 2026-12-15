import { FixScreen } from "@/components/sources/FixScreen";

export default async function FixPage(props: PageProps<"/fix/[gapId]">) {
  const { gapId } = await props.params;
  return <FixScreen gapId={gapId} />;
}
