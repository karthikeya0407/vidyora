import { filled, points, tidyList, type Entry, type Resume } from "./resume";

/**
 * The finished resume, on the screen and on paper. One column of real text in plain order, so that
 * people, screen readers and the programs some employers use can all read it.
 */
export function Sheet({ resume }: { resume: Resume }) {
  const { name, headline, phone, email, city, link, about } = resume;
  const contact = [phone, email, city, link].map((text) => text.trim()).filter(Boolean);
  const skills = tidyList(resume.skills);
  const languages = tidyList(resume.languages);
  const achievements = points(resume.achievements);
  return (
    <article className="resume-sheet">
      <header>
        <h3 className="resume-name">{name.trim() || "Your name"}</h3>
        {headline.trim() && <p className="resume-headline">{headline}</p>}
        {contact.length > 0 && (
          <ul className="resume-contact">
            {contact.map((text, index) => (
              <li key={index}>{text}</li>
            ))}
          </ul>
        )}
      </header>
      {about.trim() && (
        <Part title="About me">
          <p className="whitespace-pre-line">{about.trim()}</p>
        </Part>
      )}
      <Entries title="Education" entries={resume.education} />
      <Entries title="Experience" entries={resume.experience} />
      <Entries title="Projects" entries={resume.projects} />
      {skills && (
        <Part title="Skills">
          <p>{skills}</p>
        </Part>
      )}
      {achievements.length > 0 && (
        <Part title="Achievements">
          <Points items={achievements} />
        </Part>
      )}
      {languages && (
        <Part title="Languages">
          <p>{languages}</p>
        </Part>
      )}
    </article>
  );
}

function Part({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="resume-part">
      <h4>{title}</h4>
      {children}
    </section>
  );
}

function Entries({ title, entries }: { title: string; entries: Entry[] }) {
  const shown = filled(entries);
  if (shown.length === 0) return null;
  return (
    <Part title={title}>
      {shown.map(({ what, where, when, details }, index) => {
        const lines = points(details);
        return (
          <div key={index} className="resume-entry">
            <div className="resume-entry-top">
              <h5>{what.trim() || where}</h5>
              {when.trim() && <p>{when}</p>}
            </div>
            {what.trim() && where.trim() && <p>{where}</p>}
            {lines.length === 1 ? <p>{lines[0]}</p> : lines.length > 1 && <Points items={lines} />}
          </div>
        );
      })}
    </Part>
  );
}

function Points({ items }: { items: string[] }) {
  return (
    <ul className="resume-points">
      {items.map((item, index) => (
        <li key={index}>{item}</li>
      ))}
    </ul>
  );
}
