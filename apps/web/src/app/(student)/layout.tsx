import { StudentFrame } from "@/components/student/student-frame";

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <StudentFrame>
      <main>{children}</main>
    </StudentFrame>
  );
}
