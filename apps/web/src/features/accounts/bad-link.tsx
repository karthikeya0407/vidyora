import Link from "next/link";
import { buttonStyle } from "@/components/ui/button";
import { AccountPage } from "./account-page";

export function BadLink({ next, action }: { next: string; action: string }) {
  return (
    <AccountPage title="This link no longer works" intro="It has expired, was already used, or was not copied completely.">
      <Link href={next} className={buttonStyle()}>
        {action}
      </Link>
    </AccountPage>
  );
}
