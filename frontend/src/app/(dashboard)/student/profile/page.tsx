"use client";

import React from "react";
import ProfileView from "@/components/profile/ProfileView";

export default function StudentProfilePage() {
  return (
    <div className="space-y-6">
      <ProfileView roleFilter="student" />
    </div>
  );
}
