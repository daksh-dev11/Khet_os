import Link from "next/link";
import { btn } from "@/lib/ui";
export default function OfflinePage(){return <><p className="text-base text-ink">common.offline_banner</p><Link className={btn.secondary} href="/stage/6">stage.6.title</Link></>}
