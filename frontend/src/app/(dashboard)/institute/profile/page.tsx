"use client";

import React from "react";
import ProfileView from "@/components/profile/ProfileView";

export default function InstituteAdminProfilePage() {
  return (
    <div className="space-y-6">
      <ProfileView roleFilter="institute_admin" />
    </div>
  );
}
