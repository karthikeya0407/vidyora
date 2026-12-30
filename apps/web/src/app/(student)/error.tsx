"use client";

import { Button } from "@/components/ui/button";

export default function StudentError() {
  return (
    <div className="max-w-lg">
      <h1 className="type-display text-4xl">This page could not open</h1>
      <p className="mt-4 mb-8 text-lg text-evergreen/85">
        VIDYORA is not answering right now. After a quiet time it can need a minute or more to wake up. Your information is
        safe.
      </p>
      <Button onClick={() => window.location.reload()}>Try again</Button>
    </div>
  );
}
