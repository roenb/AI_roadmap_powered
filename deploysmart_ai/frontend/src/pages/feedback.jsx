import dynamic from "next/dynamic";
const FeedbackPage = dynamic(() => import("../components/Feedback"), {
  ssr: false,
});
export default FeedbackPage;
