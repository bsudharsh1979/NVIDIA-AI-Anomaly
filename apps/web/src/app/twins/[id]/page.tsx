"use client";

import { useParams } from "next/navigation";
import { TwinStudio } from "@/components/TwinStudio";

export default function TwinPage() {
  const { id } = useParams<{ id: string }>();
  return <TwinStudio id={id} />;
}
