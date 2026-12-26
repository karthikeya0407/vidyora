const link = "underline underline-offset-4 hover:text-evergreen";

/** The licence asks for these words on every page that uses the list. */
export function OnetCredit() {
  return (
    <p className="mt-12 max-w-prose text-evergreen/75">
      This page includes information from the{" "}
      <a href="https://www.onetcenter.org/database.html" target="_blank" rel="noreferrer" className={link}>
        O*NET 31.1 Database
      </a>{" "}
      by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA). Used under the{" "}
      <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer" className={link}>
        CC BY 4.0
      </a>{" "}
      license. O*NET® is a trademark of USDOL/ETA. VIDYORA has modified all or some of this information. USDOL/ETA has
      not approved, endorsed, or tested these modifications.
    </p>
  );
}
