import { WHATSAPP_URL } from "@/lib/whatsapp";

export function IconeWhatsApp({ className = "" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
      focusable="false"
    >
      <path d="M20.2 11.7a8.2 8.2 0 0 1-12.1 7.2L3.5 20.5l1.6-4.4a8.2 8.2 0 1 1 15.1-4.4Z" />
      <path d="M8.1 7.6c.3-.4.8-.4 1.1-.1l1.3 1.7c.2.3.2.7 0 1l-.7.8c.8 1.7 2.1 3 3.8 3.8l.8-.7c.3-.2.7-.2 1 0l1.7 1.3c.3.3.3.8-.1 1.1-.7.6-1.6.8-2.5.6-3.8-.8-6.8-3.8-7.6-7.6-.2-.9 0-1.8.6-2.5Z" />
    </svg>
  );
}

export function WidgetWhatsApp() {
  return (
    <a
      href={WHATSAPP_URL}
      target="_blank"
      rel="noopener noreferrer"
      aria-label="Conversar com o Rastro no WhatsApp"
      title="Use o Rastro no WhatsApp"
      className="fixed bottom-5 right-5 z-30 grid h-14 w-14 place-items-center rounded-full bg-[#25D366] text-white shadow-[0_10px_30px_rgba(0,0,0,0.35)] transition hover:-translate-y-1 hover:bg-[#20bd5a] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#25D366]"
    >
      <IconeWhatsApp className="h-8 w-8" />
      <span className="sr-only">Abrir nova conversa no WhatsApp</span>
    </a>
  );
}
