import { UploadScreen } from "@/components/sources/UploadScreen";

const SESSION_ID = /^[A-Za-z0-9_-]{1,64}$/;

/** `/upload?session=<id>`: the topics page sends the student here with their new session. */
export default async function UploadPage(props: PageProps<"/upload">) {
  const { session } = await props.searchParams;
  const sessionId = typeof session === "string" && SESSION_ID.test(session) ? session : null;
  return <UploadScreen sessionId={sessionId} />;
}
